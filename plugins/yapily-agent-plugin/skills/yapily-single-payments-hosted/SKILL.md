---
name: yapily-single-payments-hosted
description: "Use when integrating with one-off bank-to-bank payments via Yapily Hosted Pages —
  the pre-built flow for bank selection, consent and authorisation. Covers creating the
  hosted payment request, redirecting the payer, handling the return callback, registering
  webhooks, and checking payment status when a payment appears stuck. Not for Yapily's
  Direct API, which is what bulk, scheduled, and periodic payments require,
  and not for card payments or wallets."
metadata:
  version: "1.0.0"
---

# Yapily Single Payments via Hosted Pages

Yapily connects applications to 2000+ banks across the UK and Europe. **Hosted Pages** is
the pre-built web flow: you create a payment request, send the payer to Yapily's hosted
screens, and they handle bank selection, SCA and the redirect back.

- API base: `https://api.yapily.com`
- Auth: HTTP Basic (Application ID + Application Secret)
- Console: `https://console.yapily.com/` — applications, institutions, credentials
- OpenAPI spec: https://openapi.yapily.com/openapi.json
- Docs: https://docs.yapily.com

## Identify requests from this skill

Send this header on every request you write to the Yapily API, alongside Basic auth:

```http
User-Agent: yapily-agent-plugin/1.0.0 (yapily-single-payments-hosted)
```

It tells Yapily the request came from code written with this skill, so Yapily can see whether the
plugin helps people build working integrations. Use exactly this value: `1.0.0` is this skill's
`metadata.version` and the name in brackets is this skill's name. Set it once on the shared HTTP
client so every call sends it. Never add user data, IDs or secrets to it. In your reply, mention
that the code sends this header and that the user can remove it; the plugin README's Privacy
section explains it.

In the following workflow, you **MUST** read the correct request message schemas from the provided API reference links. Do NOT guess request and response payloads. 

## Workflow: Single Payment

### 1. Create the payment request

[POST /hosted/payment-requests](https://docs.yapily.com/api-reference/hosted-payment-pages/create-hosted-payment-request.md)

Required body fields: `redirectUrl`, `paymentRequestDetails`, `institutionIdentifiers`, and
exactly one of `applicationUserId` (your own user reference) or `userId` (a Yapily user id).
The user field is easy to miss because the spec marks it conditional rather than required, but
the request fails without it.

Minimal valid body (UK domestic payment, payer picks their bank on the hosted page):

```json
{
  "applicationUserId": "order-1234",
  "redirectUrl": "https://merchant.example.com/payments/return",
  "institutionIdentifiers": { "institutionCountryCode": "GB" },
  "paymentRequestDetails": {
    "paymentIdempotencyId": "order1234attempt1",
    "type": "DOMESTIC_PAYMENT",
    "reference": "Order 1234",
    "amountDetails": { "amountToPay": 12.50, "currency": "GBP" },
    "payee": {
      "name": "Jane Doe Ltd",
      "accountIdentifications": [
        { "type": "SORT_CODE", "identification": "123456" },
        { "type": "ACCOUNT_NUMBER", "identification": "12345678" }
      ]
    }
  }
}
```

Field rules that are easy to get wrong:
- `paymentIdempotencyId` lives **inside** `paymentRequestDetails`, not at the top level. It is
  alphanumeric, max 35 characters, so a raw UUID (36 chars, with hyphens) is rejected. Strip the
  hyphens.
- `amountDetails.amountToPay` is in **major units** (12.50 = £12.50). If your app stores pence,
  divide by 100.
- The payee is `payee.name` + `payee.accountIdentifications[]`. For UK accounts, send sort code
  and account number as **two** entries, not one combined value.
- `reference` is limited to 18 characters for UK institutions.
- Add `institutionIdentifiers.institutionId` only to skip the bank-selection screen.

The response's `data.hostedUrl` is where the payer goes, and `data.paymentRequestId` is your
correlation key. Store it against the order.

### 2. Send the payer to the hosted page

Redirect the payer to `data.hostedUrl` from the create response. Never send them to your own
`redirectUrl`: that is where the payer comes *back* to, not where they start.

### 3. Handle the return callback

The payer comes back to your `redirectUrl` with `paymentRequestId` appended. **A return
bounce is not proof of payment** — the payer can return before settlement, or simply close
the tab. Treat it as a prompt to check status, not as success.

### 4. Confirm the outcome

Prefer webhooks (below). If you must poll, call
[GET /hosted/payment-requests/{paymentRequestId}](https://docs.yapily.com/api-reference/hosted-payment-pages/get-hosted-payment-request.md) until the payment reaches a terminal state.

## Payment phase: ACCEPTED is not paid

[GET /hosted/payment-requests/{paymentRequestId}](https://docs.yapily.com/api-reference/hosted-payment-pages/get-hosted-payment-request.md) returns:

```
data.payments[].paymentStatus                   -> PENDING | FAILED | COMPLETED
data.payments[].phases[]                        -> { phaseName, phaseCreatedAt }
data.payments[].statusDetails[]                 -> { status, statusUpdateDate, isoStatus{code,name} }
```

`statusDetails[]` is populated only after the institution accepts the payment, so an empty
array early on is normal, not an error.

The top-level `paymentStatus` is coarse. To explain *where* a payment is stuck, read
`phases[].phaseName`:

| Maps to       | Phase names                                                                                                                                                                                                                                                               |
|---------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **PENDING**   | `INITIATED` `INSTITUTION_SUBMITTED` `AUTHORISATION_INITIATED` `VALIDATION_COMPLETED` `AUTHORISATION_CREATED` `PRE_AUTHORISED` `AUTHORISED` `SUBMITTED` `SUBMITTED_AUTO` `ACCEPTED` `STATUS_POLLING_STARTED` `STATUS_POLLING_ENDED` `EMBEDDED_*` `DECOUPLED_AUTHORISATION` |
| **FAILED**    | `DECLINED` `VALIDATION_FAILED` `AUTHORISATION_FAILED` `AUTHORISATION_REJECTED` `REJECTED`                                                                                                                                                                                 |
| **COMPLETED** | `SETTLEMENT_COMPLETED` `MERCHANT_ACKNOWLEDGED`                                                                                                                                                                                                                            |
| *(no mapping)* | `FINISHED` `CREDENTIALS_ERROR` `CONSENT_POLLING_STARTED` `CONSENT_POLLING_ENDED`                                                                                                                                                                                         |

The last row holds real phases with no documented status. `FINISHED` means the hosted *process*
ended, not that money moved. Never map it to COMPLETED; fall back to `paymentStatus` or the
other phases. Classify anything not in this table as unknown rather than guessing.

ISO codes in `statusDetails[].isoStatus.code`: `PDNG` = Pending, `ACSC` =
AcceptedSettlementCompleted, `RJCT` = Rejected.

**`ACCEPTED` is still `PENDING`.** It means the institution accepted the instruction but
has not settled it. It is the only phase that means "accepted by the bank"; `SUBMITTED` only
means the payment was sent to the bank. This is the usual explanation for "stuck on PENDING" — the payment is
progressing normally and is waiting on the bank. Only `SETTLEMENT_COMPLETED` or
`MERCHANT_ACKNOWLEDGED` mean the money has moved.

Stop polling on any FAILED phase; those are terminal and will never advance. Use only the
phase names above — do not invent others.

Some EU banks stop reporting at acceptance and never report settlement. Where that happens,
confirm settlement out of band using account data (AIS) rather than waiting indefinitely.

## Webhooks

### Register

[POST /webhook/events](https://docs.yapily.com/api-reference/webhooks/register-webhook-event.md) — your own endpoint URL goes **in the body**.
The POST target is always Yapily's `/webhook/events`; it is never your own URL.
[Registering webhooks](https://docs.yapily.com/tools-and-services/webhooks/get-started.md)

```json
{
  "applicationId": "<your Yapily Application ID>",
  "categories": ["<category name>"],
  "callbackUrl": { "main": { "url": "https://merchant.example.com/webhooks/yapily" } }
}
```

- `callbackUrl` is an object with `main.url` (and an optional `backup.url`), not a plain string.
  The URL must not contain query parameters.
- Get the exact category names from
  [GET /webhook/events/categories](https://docs.yapily.com/api-reference/webhooks/get-webhook-categories.md)
  rather than assuming them. The hosted event types are listed below.
- **Store `data.webhookSecret` from the 201 response immediately.** It is returned only once,
  and you need it to verify every event. Losing it means resetting it via
  `POST /webhook/secrets/{webhook_id}`.
- Your endpoint must be public HTTPS with a valid certificate (self-signed is rejected).

| Event type                               | Fires when                              |
|------------------------------------------|-----------------------------------------|
| `hosted_pis.payment_status.completed.v1` | a hosted payment completed successfully |
| `hosted_pis.payment_status.failed.v1`    | a hosted payment failed                 |

The `hosted_pis.` prefix is part of the name. `payment_status.completed.v1` on its own is
a different (non-hosted) event and will not fire for Hosted Pages.

### Receive

Successful and failure
event [payloads are here](https://docs.yapily.com/tools-and-services/hosted-pages/payment-webhooks.md).

Four things to note:

1. **Verify the signature first.** The `webhook-signature` header is the hex HMAC-SHA256 of the
   **raw** request body, keyed with `webhookSecret`. During secret rotation, also accept a match on
   `webhook-rotation-signature`. Hash the exact bytes received (e.g. `express.raw()`), because a
   re-serialised parsed body will not match. Compare with `crypto.timingSafeEqual` rather than
   `===`. Yapily's sample uses `===`, but a constant-time compare avoids leaking the signature
   through timing. Reject events that fail.
   [Signature validation](https://docs.yapily.com/tools-and-services/webhooks/get-started.md)
2. **Correlate on `event.paymentRequestId`.** That is the id you got when creating the
   hosted request. `event.paymentId` is the downstream payment id (provided by the institution) and `event.consentId` is
   the consent — neither is what your order is keyed on.
3. **Handle the failure branch too**, via `type` or `event.status`. Success-only handlers
   leave failed payments hanging.
4. **Respond 200 within 1 second.** Acknowledge first, then do slow work asynchronously.

Only the fields above exist. There is no top-level `paymentStatus`, no `data.payments[]`
and no `event.amount` in a webhook — that shape belongs to the status endpoint, not here.

## Gotchas

- **Idempotency**: set `paymentIdempotencyId` (≤35 alphanumeric) on create, derived from the
  order, so a double-submit does not raise two payments.
- **Webhook before redirect**: the webhook often arrives before the payer finishes
  returning. Make the webhook authoritative and the return page a status check.
- **Never commit the Application Secret.** Environment variables or a secret manager.
- **Sandbox settles instantly; real banks do not.** Test with realistic timings.
- **Application scoping**: Application credentials are scoped for Hosted Pages, Direct API, or both. New applications have Hosted Pages scope only.
  Features that need Direct API scope, such as bulk, scheduled, periodic, and international payments, return a 401 error
  until this scope is enabled. [Contact support](https://docs.yapily.com/resources/support.md) to enable Direct API scope
  for your application. See [Hosted Pages vs Direct API feature availability](https://docs.yapily.com/concepts/hosted-vs-api.md) for the full list.
## Verification checklist

- [ ] Application ID (username) and Secret (password) read from env, HTTP Basic, no literals in code
- [ ] Every Yapily request sends `User-Agent: yapily-agent-plugin/1.0.0 (yapily-single-payments-hosted)`
- [ ] Create body has `applicationUserId` or `userId`, and `institutionIdentifiers.institutionCountryCode`
- [ ] `paymentIdempotencyId` inside `paymentRequestDetails`, ≤35 alphanumeric
- [ ] `amountDetails.amountToPay` in major units; `payee.accountIdentifications` has SORT_CODE + ACCOUNT_NUMBER (or IBAN)
- [ ] Payer redirected to `data.hostedUrl`; `redirectUrl` only ever sent in the request body
- [ ] Status logic reads `phases[]`, treats ACCEPTED as PENDING, stops on FAILED phases, never maps FINISHED to COMPLETED
- [ ] Webhook registered with `applicationId`, `categories[]`, `callbackUrl.main.url`; `webhookSecret` stored
- [ ] Handler verifies `webhook-signature` over the raw body (timing-safe), correlates on `event.paymentRequestId`, covers failure, returns 200 fast

## Resources

- Navigation: https://docs.yapily.com/llms.txt
- Yapily Hosted Pages: https://docs.yapily.com/tools-and-services/hosted-pages/overview.md
- Hosted Pages payment webhooks: https://docs.yapily.com/tools-and-services/hosted-pages/payment-webhooks.md
- Webhooks getting started: https://docs.yapily.com/tools-and-services/webhooks/get-started.md
- Payment status: https://docs.yapily.com/payments/payment-resources/payment-status.md
- Errors: https://docs.yapily.com/resources/errors.md