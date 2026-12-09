---
name: yapily-cvrp-hosted
description: "Use when building an integration for UK commercial variable recurring payments
  (cVRP) with Yapily Hosted Pages — the pre-built flow for bank selection, consent
  and authorisation — so a payer authorises once and a business can then collect repeat
  payments without re-authorising each one. Covers creating the VRP consent, sending the
  payer to authorise, executing payments against an active consent, and handling consent
  status and revocation. cVRP is UK-only: domestic GBP payments from personal current
  accounts, for the use cases the UKPI scheme allows. Not for one-off single payments,
  and not for Yapily's Direct API, where you build your own bank-selection and consent UI."
metadata:
  version: "1.0.0"
---

# Yapily cVRP via Hosted Pages

Commercial VRP lets a payer authorise a **mandate** once; afterwards your business pulls
individual payments against it without sending the payer back to their bank. Hosted Pages
is the pre-built mandate-setup flow — it handles bank selection, the regulatory disclosure
screens and SCA.
Before using cVRP, customers need to get in contact with Yapily Support to set up VRP Mandate 
templates and merchant configs.

cVRP in Yapily has two phases:

1. **Mandate setup**: Run once per payer, via Hosted Pages. Ends with a `consentToken`.
2. **Payment execution**: Run many times. Involves a direct API call carrying the `consentToken`. No redirect,
   no hosted page, no payer involvement.

- API base: `https://api.yapily.com`
- Auth: HTTP Basic (Application ID + Application Secret)
- Console: `https://console.yapily.com/`
- OpenAPI spec: https://openapi.yapily.com/openapi.json

**cVRP is Private Beta** — access is arranged through your Customer Success Manager.
There is no official Yapily SDK or npm package; call the REST API directly.

## Who can use cVRP

cVRP is **UK-only**. It runs under the UK Payments Initiative (UKPI) Multi-Lateral Agreement
(MLA), and every mandate must meet all of these:

- Payments are domestic to the UK and in **GBP**. No other countries or currencies.
- The payer pays from a **personal current account**. Business accounts are excluded.
- The use case is one of the MLA's **in-scope use cases**. Wave 1 covers:
  - **Utilities and telecoms:** electricity and gas (Ofgem-licensed), water (Ofwat-licensed),
    broadband, landline and mobile (Ofcom-licensed)
  - **Rail:** National Rail tickets and season passes
  - **Regulated financial services:** mortgage repayments to an FCA-regulated lender, pension
    contributions to a master trust, payments into FSCS-protected products such as savings
    accounts, ISAs and investment accounts
  - **E-money:** topping up an account with an FCA-authorised e-money institution
  - **Charities:** donations to registered charities through a charity platform provider
- Mandate limits (maximum per payment, frequency and periodic limit) are proportionate to what
  the payer would reasonably expect to pay for that service.

Using cVRP for anything else breaches the MLA. Check the request against these rules before
writing code:

- **Clearly out of scope** (outside the UK, not GBP, a business account, or a use case not on the
  list): **don't build the cVRP integration**. Tell the user cVRP isn't available for their case
  and suggest they contact Yapily.
- **Unclear** (for example, a subscription that might fall under a listed category, or a payee
  whose licence you don't know): say what's unclear and ask the user before writing code.
- **Clearly in scope:** build it, and tell the user to confirm the use case with Yapily if they
  haven't already. Yapily's docs ask integrators to do this before building, and Yapily has to
  enable cVRP and set up the mandate templates anyway.

The list of use cases will grow; check the
[current scope](https://docs.yapily.com/payments/vrps/additional-information.md#scope).

## When to use this skill

- Repeat collections from UK payers for an in-scope use case (see
  [Who can use cVRP](#who-can-use-cvrp)), such as energy or broadband bills, rail season tickets,
  mortgage repayments or e-money top-ups
- Setting up a cVRP mandate through the hosted flow
- Executing or retrying a payment against an existing mandate
- Diagnosing a mandate that will not authorise, or payments rejected against a live one

## When NOT to use this skill

- **Businesses or payers outside the UK, non-GBP payments, business accounts, or use cases
  outside the MLA** — cVRP isn't available. See [Who can use cVRP](#who-can-use-cvrp).
- **One-off payments** — use the single-payments Hosted Pages skill.
- **Bulk payments**
- **Sweeping VRP** — moving money between accounts the *same person* owns. Different
  endpoints (`/variable-recurring-payments/sweeping/consents`) and **not a Hosted Pages
  flow** — sweeping returns an authorisation URL you redirect to directly.
- **Direct Debit / card-on-file recurring billing** — different rails entirely.
- **Reading account data** — use the data skill.

## Authentication

[Yapily API Authentication](https://docs.yapily.com/api-reference/authentication.md)
HTTP Basic, and only HTTP Basic. Application ID (key) as username, Application Secret as
password, both from environment variables.

Bearer tokens, `x-api-key` headers and OAuth client-credentials exchange are **not**
supported and will return 401.

Note the two distinct credentials: **Basic auth** identifies *your application* to Yapily
on every call. The **`consent` header** carries the mandate's `consentToken` and authorises
charges against it. Send both on funds confirmation and on payment execution.

## Identify requests from this skill

Send this header on every request you write to the Yapily API, alongside Basic auth:

```http
User-Agent: yapily-agent-plugin/1.0.0 (yapily-cvrp-hosted)
```

It tells Yapily the request came from code written with this skill, so Yapily can see whether the
plugin helps people build working integrations. Use exactly this value: `1.0.0` is this skill's
`metadata.version` and the name in brackets is this skill's name. Set it once on the shared HTTP
client so every call sends it. Never add user data, IDs or secrets to it. In your reply, mention
that the code sends this header and that the user can remove it; the plugin README's Privacy
section explains it.

## Endpoints

| Task                          | Method + path                                                                                                                                                                  |
|-------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Create hosted mandate request | [POST /hosted/vrp-requests/commercial](https://docs.yapily.com/api-reference/hosted-vrp-pages/create-hosted-commercial-vrp-request.md)                                         |
| Check it / collect the token  | [GET /hosted/vrp-requests/commercial/{requestId}](https://docs.yapily.com/api-reference/hosted-vrp-pages/get-hosted-commercial-vrp-request.md)                                 |
| Check funds before charging   | [POST /variable-recurring-payments/funds-confirmation](https://docs.yapily.com/api-reference/variable-recurring-payments/confirm-funds-for-vrp-payment.md)                     |
| **Execute a payment**         | [POST /variable-recurring-payments/payments](https://docs.yapily.com/api-reference/variable-recurring-payments/create-vrp-payment.md)                                          |
| Payment details               | [GET /variable-recurring-payments/payments/{paymentId}/details](https://docs.yapily.com/api-reference/variable-recurring-payments/get-vrp-payment-details.md)                  |
| Mandate details               | [GET /variable-recurring-payments/commercial/consents/{consentId}](https://docs.yapily.com/api-reference/variable-recurring-payments/get-commercial-vrp-consent-details.md)    |
| Extend a dormant mandate      | [POST /variable-recurring-payments/commercial/consents/{consentId}/extend](https://docs.yapily.com/api-reference/variable-recurring-payments/extend-commercial-vrp-consent.md) |
| Revoke a mandate              | [DELETE /consents/{consentId}](https://docs.yapily.com/api-reference/consents/delete-consent.md)                                                                               |

Note the asymmetry: the hosted path is under `/hosted/vrp-requests/commercial`, but
everything afterwards lives under `/variable-recurring-payments/`. Revocation is on the
generic `/consents/{consentId}`, not under the VRP tree.

**The path parameter is `{requestId}`** — plain, not prefixed. This differs from the
single-payment and data hosted flows, which use longer prefixed names. Do not carry the
habit across.

## The two URLs

```
redirectUrl   you send it, in the request body   ->  YOUR callback; where the payer returns
hostedUrl     Yapily returns it, in data         ->  where you send the PAYER
```

Redirect the payer to `data.hostedUrl`. Never to `redirectUrl`.

In the following workflow, you **MUST** read the correct request message schemas from the provided API reference links. Do NOT guess request and response payloads.

## Workflow - cVRP mandate setup

### 1. Select a supported institution

Select a supported institution by:

a. Looking at our [institution coverage](https://docs.yapily.com/payments/vrps/coverage.md)

b. Search for institutions that support commercial VRP feature
via [GET /institutions](https://docs.yapily.com/api-reference/institutions/get-institutions.md)

### 2. Create the hosted mandate request

Call [POST /hosted/vrp-requests/commercial](https://docs.yapily.com/api-reference/hosted-vrp-pages/create-hosted-commercial-vrp-request.md).
Minimal body for "up to £30 per charge, £60 per month":

```json
{
  "applicationUserId": "customer-1234",
  "institutionIdentifiers": { "institutionCountryCode": "GB" },
  "redirectUrl": "https://merchant.example.com/mandate/return",
  "controlParameters": {
    "maxAmountPerPayment": { "amount": 30.00, "currency": "GBP" },
    "periodicLimit": {
      "frequency": "MONTHLY",
      "totalMaxAmount": { "amount": 60.00, "currency": "GBP" }
    }
  },
  "riskDetails": {
    "paymentContextCode": "BillingGoodsAndServicesInAdvance",
    "paymentPurposeCode": "OTHR",
    "categoryPurposeCode": "OTHR",
    "merchantCustomerId": "customer-1234",
    "isPayeePrepopulated": true
  }
}
```

Field rules that are easy to get wrong:
- Required top level: `applicationUserId` (required here, not optional as in other hosted flows),
  `institutionIdentifiers`, `redirectUrl`, `controlParameters`, `riskDetails`.
- `controlParameters.maxAmountPerPayment` and `controlParameters.periodicLimit` are both required.
  `periodicLimit` is a **single object** (not an array) with `frequency` (`DAILY`, `WEEKLY`,
  `EVERY_TWO_WEEKS`, `MONTHLY`, `YEARLY`) and `totalMaxAmount`. The OpenAPI file's own example
  shows `maxAmount` there, but the schema and API reference both say `totalMaxAmount`. Use that.
  `validFrom` / `validTo` are optional.
- Amounts are `{ amount, currency }` in **major units** (30.00 = £30).
- `riskDetails` needs all five: `paymentContextCode` (one of `BillingGoodsAndServicesInAdvance`,
  `BillingGoodsAndServicesInArrears`, `EcommerceMerchantInitiatedPayment`, `FaceToFacePointOfSale`,
  `TransferToSelf`, `TransferToThirdParty`), `paymentPurposeCode` and `categoryPurposeCode` (ISO 20022
  external codes), `merchantCustomerId`, and the boolean `isPayeePrepopulated`.
- Optional `initiationDetails` carries `reference` and `payee`.

The response gives `data.requestId` (store it before redirecting) and `data.hostedUrl` (send the
payer there).

### 2b. Collect the consent token

The payer returns to your `redirectUrl`. That is not proof of authorisation. Call
[GET /hosted/vrp-requests/commercial/{requestId}](https://docs.yapily.com/api-reference/hosted-vrp-pages/get-hosted-commercial-vrp-request.md):

```
data.status.currentStatus  -> started | created | awaiting | succeed | rejected | failed | expired
data.result.consentId      -> store; needed to inspect, extend or revoke the mandate
data.result.consentToken   -> store encrypted; authorises every charge
```

- Proceed only on `succeed` (lowercase, not `SUCCEEDED` or `AUTHORIZED`).
- `rejected`, `failed` and `expired` are terminal: start a new mandate request.
- `started`, `created`, `awaiting` or a missing status mean the request is still in progress.
- The token and consent id are under **`data.result`**, not directly on `data`.

### 3. Confirm availability of funds

a.
Call [POST /variable-recurring-payments/funds-confirmation](https://docs.yapily.com/api-reference/variable-recurring-payments/confirm-funds-for-vrp-payment.md)
and specify the expected payment amount.

b. Verify from the response whether the payer has sufficient funds to execute the payment.
The body is `{ "paymentAmount": { "amount": 9.99, "currency": "GBP" } }` with the `consent`
header. The boolean is nested: `data.fundsAvailable.fundsAvailable` (with
`data.fundsAvailable.fundsAvailableAt`).

Call it before each charge. The [VRP getting-started guide](https://docs.yapily.com/payments/vrps/get-started.md)
calls this step optional but recommended: it gives you a clear "insufficient funds" answer instead of a
vague rejection from the payment call. 

### 4. Execute a payment

a.
Call [POST /variable-recurring-payments/payments](https://docs.yapily.com/api-reference/variable-recurring-payments/create-vrp-payment.md) .

```http
POST /variable-recurring-payments/payments
Authorization: Basic <...>
User-Agent: yapily-agent-plugin/1.0.0 (yapily-cvrp-hosted)
consent: <consentToken>
Content-Type: application/json

{
  "paymentIdempotencyId": "cust1234inv202610",
  "psuAuthenticationMethod": "SCA_NOT_REQUIRED",
  "psuInteractionType": "PSU_NOT_PRESENT",
  "paymentAmount": { "amount": 9.99, "currency": "GBP" }
}
```

- Required: `paymentIdempotencyId` (alphanumeric, max 35 chars), `psuAuthenticationMethod`
  (`SCA_REQUIRED` | `SCA_NOT_REQUIRED`) and `paymentAmount`.
- `psuInteractionType` (`PSU_PRESENT` | `PSU_NOT_PRESENT`) is marked Conditional but is mandatory for
  cVRP. A scheduled or biller-initiated charge, such as a monthly renewal from a cron job, is
  `PSU_NOT_PRESENT`.
- Derive `paymentIdempotencyId` from the charge (customer and billing period), so a retry of the same
  charge reuses it and cannot double-charge.
- The amount must be within the mandate's limits, or the bank rejects it.
- Store the response's `data.id` as the payment id. Webhooks correlate on it.
- `data.status` is a PaymentStatus. `PENDING` and `COMPLETED_SETTLEMENT_IN_PROCESS` mean in flight.
  Only `COMPLETED` (or the completed webhook) is final. `FAILED` and `DECLINED` are failures.
- You can execute any number of payments within the limits. Confirm funds before each one (see step 3).

### 5. Use webhook notifications to get notified once a payment is processed

Register at [POST /webhook/events](https://docs.yapily.com/api-reference/webhooks/register-webhook-event.md). The POST
target is always Yapily's `/webhook/events`;
your own URL goes **in the body**, under `callbackUrl.main`.

```http
POST /webhook/events
Authorization: Basic <...>
User-Agent: yapily-agent-plugin/1.0.0 (yapily-cvrp-hosted)
Content-Type: application/json

{
  "applicationId": "<your application id>",
  "categories": ["commercial_vrp.payment_status.completed.v1",
                 "commercial_vrp.payment_status.failed.v1"],
  "callbackUrl": { "main": { "url": "https://merchant.example.com/webhooks/yapily" } }
}
```

- `callbackUrl.main` is an **object with a `url` field**, not a string. An optional
  `callbackUrl.backup.url` is a fallback.
- **The callback URL must not contain query parameters.** Yapily returns 400 if it does.
- **Store `data.webhookSecret` from the 201 response immediately.** It is returned only once, and you
  need it to verify every event.
- Add `commercial_vrp.dormant_consent.warning.v1` to `categories` if you want the dormancy warning
  (see Mandate lifecycle).

Event types:

| Event                                        | Fires when                                             |
|----------------------------------------------|--------------------------------------------------------|
| `commercial_vrp.payment_status.completed.v1` | a cVRP payment completed                               |
| `commercial_vrp.payment_status.failed.v1`    | a cVRP payment failed                                  |
| `commercial_vrp.dormant_consent.warning.v1`  | a mandate is approaching the 13-month dormancy cut-off |

The `commercial_vrp.` prefix matters — the `hosted_pis.*` events belong to single payments
and will not fire here. The authoritative list for your application is
[GET /webhook/events/categories](https://docs.yapily.com/api-reference/webhooks/get-webhook-categories.md).

The structure of a webhook notification
message [is described here](https://docs.yapily.com/payments/vrps/get-started.md).

**Correlate on `event.paymentId`** against the payment id you stored at execution. Unlike
the single-payment flow there is no request id in the payload — the mandate's own id is
not carried either, so your own record must map payment id to customer.

Payment event payload:

```
{ id, applicationId, type,
  event: { paymentId, statusDetails: { status, isoStatus: { code, name }, statusUpdateDate } },
  metadata: { tracingId, user } }
```

**Verify the signature before trusting an event.** The `webhook-signature` header is the hex
HMAC-SHA256 of the **raw** request body, keyed with `webhookSecret`. During secret rotation, also
accept `webhook-rotation-signature`. Hash the exact bytes received (e.g. `express.raw()`), because a
re-parsed body won't match. Compare with `crypto.timingSafeEqual`, not `===`. If no secret is
configured, reject events rather than accepting them unverified.
[Signature validation](https://docs.yapily.com/tools-and-services/webhooks/get-started.md)

**Respond 200 within 1 second**, then do slow work (database updates, emails) asynchronously.


## Mandate lifecycle

- **Dormancy:** a mandate unused for 13 consecutive months must be cancelled. Yapily sends
  `commercial_vrp.dormant_consent.warning.v1` first; you then have **48 hours** to call
  [POST /variable-recurring-payments/commercial/consents/{consentId}/extend](https://docs.yapily.com/api-reference/variable-recurring-payments/extend-commercial-vrp-consent.md). That endpoint
  exists only for dormancy extension — do not use it as a general renewal.
- **Revocation:** [DELETE /consents/{consentId}](https://docs.yapily.com/api-reference/consents/delete-consent.md) when the customer cancels. Do this; a live
  mandate the customer thinks they cancelled is a complaint. Deleting the token from your own
  database is not enough, because the bank-side mandate stays live.
- **Inspecting a mandate:** [GET /variable-recurring-payments/commercial/consents/{consentId}](https://docs.yapily.com/api-reference/variable-recurring-payments/get-commercial-vrp-consent-details.md)
  returns its status and control parameters (limits), so support can see what the payer agreed to.
- **Expiry:** `controlParameters.validTo`, if you set one, ends the mandate on that date.

## Gotchas

- **`psuInteractionType` is effectively mandatory** for cVRP despite reading as Conditional.
- **Rejections:** map Yapily errors (HTTP status plus `error.issues[].code` and `message`) to a reason
  support can act on, such as over the cap, insufficient funds or mandate inactive. Don't swallow or
  blindly retry them.
- **`COMPLETED_SETTLEMENT_IN_PROCESS` is not settled.**
- **Limits are enforced per mandate.** Track your own spend against `periodicLimit` so you
  can surface "monthly cap reached" rather than a bare rejection.
- **`paymentIdempotencyId` caps at 35 characters.** A UUID plus a prefix can overflow it.
- **Treat `consentToken` as a credential.** Encrypt at rest, never log, never expose to a
  browser — it authorises charges.
- **Setup is the slow path, execution is the fast one.** Do not rebuild a mandate per
  payment; that defeats the product.
- **Application scoping**: Application credentials are scoped for Hosted Pages, Direct API, or both. New applications have Hosted Pages scope only. 
  Features that need Direct API scope, such as bulk, scheduled, periodic, and international payments, return a 401 error
  until this scope is enabled. [Contact support](https://docs.yapily.com/resources/support.md) to enable Direct API scope
  for your application. See [Hosted Pages vs Direct API feature availability](https://docs.yapily.com/concepts/hosted-vs-api.md) for the full list.

## Verification checklist

- [ ] The use case is eligible: UK business and payer, GBP, personal current account, and in
  scope under the UKPI MLA
- [ ] Application ID and Secret from env, HTTP Basic, no literals in code
- [ ] Every Yapily request sends `User-Agent: yapily-agent-plugin/1.0.0 (yapily-cvrp-hosted)`
- [ ] [POST /hosted/vrp-requests/commercial](https://docs.yapily.com/api-reference/hosted-vrp-pages/create-hosted-commercial-vrp-request.md) includes `applicationUserId`, `controlParameters` (`maxAmountPerPayment`, `periodicLimit.frequency` + `totalMaxAmount`) and all five `riskDetails` fields
- [ ] Payer redirected to `data.hostedUrl`; `redirectUrl` only ever sent in the body
- [ ] `requestId` stored before redirect
- [ ] `data.status.currentStatus` compared against `succeed` (lowercase)
- [ ] `rejected` / `failed` / `expired` handled as terminal
- [ ] `data.result.consentId` and `data.result.consentToken` stored, token encrypted
- [ ] Execution sends `consent` header plus `paymentIdempotencyId`,
  `psuAuthenticationMethod`, `psuInteractionType`
- [ ] `COMPLETED_SETTLEMENT_IN_PROCESS` treated as in-flight, not success
- [ ] (Optional, recommended) Funds confirmed before each charge, reading `data.fundsAvailable.fundsAvailable` 
- [ ] Scheduled charges use `psuInteractionType: PSU_NOT_PRESENT`; `paymentIdempotencyId` ≤35 chars, stable per charge
- [ ] Webhooks registered with `commercial_vrp.*` categories and `callbackUrl.main.url` (an object, not a string)
- [ ] Webhook secret persisted from the registration response
- [ ] Signature verified over the raw body, before JSON parsing
- [ ] Dormancy warning handled within 48 hours; revocation wired to customer cancellation

## Resources

- Navigation: https://docs.yapily.com/llms.txt
- VRP getting started: https://docs.yapily.com/payments/vrps/get-started.md
- cVRP scope and in-scope use cases: https://docs.yapily.com/payments/vrps/additional-information.md#scope
- Webhooks getting started: https://docs.yapily.com/tools-and-services/webhooks/get-started.md
- Payment status: https://docs.yapily.com/payments/payment-resources/payment-status.md
- Errors: https://docs.yapily.com/resources/errors.md
