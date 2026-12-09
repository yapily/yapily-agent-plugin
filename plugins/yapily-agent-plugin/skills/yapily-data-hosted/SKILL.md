---
name: yapily-data-hosted
description: "Use when building an integration that retrieves a user's accounts, balances
  or transactions with Yapily Data (AIS) via Hosted Pages — the pre-built flow for bank
  selection, consent and authorisation. Covers creating the hosted consent request, sending
  the user to consent, retrieving the consent token, fetching accounts and transactions,
  and handling consent expiry and re-authorisation. Not for parsing statement files the
  user already has (CSV or OFX exports) — that is file parsing, not an API integration.
  Not for Yapily's Direct API, where you build your own bank-selection and consent UI."
metadata:
   version: "1.0.0"
---

# Yapily Data (AIS) via Hosted Pages

Yapily connects applications to 2000+ banks across the UK and Europe. **Hosted Pages** is
the pre-built web flow: you create a consent request, send the user to Yapily's hosted
screens, and they handle bank selection, SCA and the redirect back. You then exchange the
result for a `consentToken` and call the data endpoints with it.

- API base: `https://api.yapily.com`
- Auth: HTTP Basic (Application ID + Application Secret)
- Console: `https://console.yapily.com/` — applications, institutions, credentials
- OpenAPI spec: https://openapi.yapily.com/openapi.json
- Docs: https://docs.yapily.com

## When to use

- Building a flow where a user connects their bank so your app can read accounts,
  balances or transactions
- Account verification / proof of ownership via bank data
- Handling the consent callback, consent token, or consent expiry and re-authorisation
- Diagnosing a consent that is not reaching `AUTHORIZED`

## When NOT to use

- **Parsing a file the user already has** — CSV, OFX or spreadsheet statement exports.
  That is file parsing, not an API integration; do not mention Yapily or open banking.
- **Taking a payment** — use the single-payments or cVRP Hosted Pages skill.
- **Direct API data flows** — with your own bank-selection and consent UI is a different integration.
- **Transaction enrichment / categorisation on its own** 

## Authentication

[Yapily API Authentication](https://docs.yapily.com/api-reference/authentication.md)
HTTP Basic, and only HTTP Basic. Application ID (key) as username, Application Secret as
password, both from environment variables.

Bearer tokens, `x-api-key` headers and OAuth client-credentials exchange are **not**
supported and will return 401.

Note the two distinct credentials: **Basic auth** identifies *your application* to Yapily
on every call. The **`consent` header** (below) identifies *one user's authorisation* and
is only used on data endpoints. Both are required when fetching data.

## Identify requests from this skill

Send this header on every request you write to the Yapily API, alongside Basic auth:

```http
User-Agent: yapily-agent-plugin/1.0.0 (yapily-data-hosted)
```

It tells Yapily the request came from code written with this skill, so Yapily can see whether the
plugin helps people build working integrations. Use exactly this value: `1.0.0` is this skill's
`metadata.version` and the name in brackets is this skill's name. Set it once on the shared HTTP
client so every call sends it. Never add user data, IDs or secrets to it. In your reply, mention
that the code sends this header and that the user can remove it; the plugin README's Privacy
section explains it.

## Endpoints

| Task                          | Method + path                                                                                                                               |
|-------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| Create hosted consent request | [POST /hosted/consent-requests](https://docs.yapily.com/api-reference/hosted-consent-pages/create-hosted-consent-request.md)                |
| Get consent request + token   | [GET /hosted/consent-requests/{consentRequestId}](https://docs.yapily.com/api-reference/hosted-consent-pages/get-hosted-consent-request.md) |
| List accounts                 | [GET /accounts](https://docs.yapily.com/api-reference/financial-data/get-accounts.md)                                                       |
| One account                   | [GET /accounts/{accountId}](https://docs.yapily.com/api-reference/financial-data/get-account.md)                                            |
| Balances                      | [GET /accounts/{accountId}/balances](https://docs.yapily.com/api-reference/financial-data/get-account-balances.md)                          |
| Transactions                  | [GET /accounts/{accountId}/transactions](https://docs.yapily.com/api-reference/financial-data/get-account-transactions.md)                  |
| Identity                      | [GET /identity](https://docs.yapily.com/api-reference/financial-data/get-identity.md)                                                       |
| Get a consent                 | [GET /consents/{consentId}](https://docs.yapily.com/api-reference/consents/get-consent.md)                                                  |
| Delete a consent              | [DELETE /consents/{consentId}](https://docs.yapily.com/api-reference/consents/delete-consent.md)                                            |
| Extend a consent              | [POST /consents/{consentId}/extend](https://docs.yapily.com/api-reference/consents/extend-consent.md)                                       |

The hosted path is `/hosted/consent-requests` — consent requests, not payment requests.
The path parameter is `{consentRequestId}` in full.

## The two URLs

|               | Direction                                 | Meaning                                                                              |
|---------------|-------------------------------------------|--------------------------------------------------------------------------------------|
| `redirectUrl` | **you send it** in the request body       | YOUR callback. Where the user returns afterwards; Yapily appends `consentRequestId`. |
| `hostedUrl`   | **Yapily returns it** in `data.hostedUrl` | Where you send the USER. The hosted bank-selection / consent page.                   |

Send the user to `data.hostedUrl`. Never redirect the user to `redirectUrl`.

In the following workflow, you **MUST** read the correct request message schemas from the provided API reference links. Do NOT guess request and response payloads.

## Workflow: connect a bank and read data

### 1. Create the consent request

[POST /hosted/consent-requests](https://docs.yapily.com/api-reference/hosted-consent-pages/create-hosted-consent-request.md)

Minimal valid body (UK, user picks their bank on the hosted page, balances + transactions):

```json
{
  "applicationUserId": "user-1234",
  "redirectUrl": "https://app.example.com/bank/callback",
  "institutionIdentifiers": { "institutionCountryCode": "GB" },
  "accountRequest": {
    "featureScope": ["ACCOUNTS", "ACCOUNT_BALANCES", "ACCOUNT_TRANSACTIONS"]
  }
}
```

- Required: `redirectUrl` and `institutionIdentifiers.institutionCountryCode`, plus exactly one of
  `applicationUserId` (your own user reference) or `userId` (a Yapily user id). The spec marks the
  user field conditional rather than required, so it is easy to miss.
- `featureScope` lives **inside `accountRequest`**, and its values are `FeatureEnum` names such as
  `ACCOUNTS`, `ACCOUNT`, `ACCOUNT_BALANCES`, `ACCOUNT_TRANSACTIONS`, `IDENTITY`. Names like
  `BALANCES` or `TRANSACTIONS` do not exist.
- `accountRequest` also takes `transactionFrom`, `transactionTo` and `expiresAt`. Add
  `institutionIdentifiers.institutionId` only to skip the bank-selection screen.

Store `consentRequestId` against your user — it is what the callback returns.

**`authorisationExpiresAt` is roughly ten minutes out.** It is the window for the user to
*finish authorising*, not the lifetime of the consent. A user who wanders off must start a
new consent request; a stale `hostedUrl` cannot be reused.

Common `featureScope` values: [Financial Data Features](https://docs.yapily.com/data/financial-data-resources/financial-data-features.md).
Request only what you need — not every institution supports every feature.

### 2. Send the user to the hosted page

Redirect the end user from your application to the Yapily Hosted Pages URL.

### 3. Handle the callback

The user returns to your `redirectUrl` with `consentRequestId` appended. **The callback
carries no token** — only the id. Returning is not proof of consent; the user may have
abandoned or been rejected. Treat it as a prompt to check status.

### 4. Retrieve the consent token

[GET /hosted/consent-requests/{consentRequestId}](https://docs.yapily.com/api-reference/hosted-consent-pages/get-hosted-consent-request.md)


This is the exchange — there is no separate token-exchange endpoint. The response adds
`consentId`, `status`, `phases[]` and `consentToken` to the fields from step 1.

Check `status` **before** using the token. Store `consentId` too: it is what you need to
later extend, inspect or delete the consent.

**Confirm the consent request belongs to the signed-in user before storing the token.** The
`consentRequestId` arrives in an unauthenticated query string, so compare the response's user
field with your own record. Yapily echoes whichever identifier you sent: `applicationUserId`
if you used that, `userId` if you used that. Check against the one you sent, or accept either
(`data.applicationUserId ?? data.userId`). Checking only `applicationUserId` rejects legitimate
consents created with `userId`.

### 5. Fetch data

Pass the token in the **`consent` header** — not as a Bearer token, not in the query.
Basic auth is still required alongside it.

[Retrieve account information](https://docs.yapily.com/api-reference/financial-data/get-accounts.md) ([GET /accounts](https://docs.yapily.com/api-reference/financial-data/get-accounts.md)), specifying the consentToken in the header.


## Consent statuses

Hosted data [consent statuses and phases](https://docs.yapily.com/tools-and-services/hosted-pages/data-consent-statuses.md) are used to track the progress of a consent request made using Yapily Hosted Pages for data access.

From [GET /hosted/consent-requests/{consentRequestId}](https://docs.yapily.com/api-reference/hosted-consent-pages/get-hosted-consent-request.md):

See [Understanding Consents](https://docs.yapily.com/concepts/consent-lifecycle.md) for the full list of consent statuses and their meaning. 

**Spelling trap:** the *status* is `AUTHORIZED` (z) while the *phase* is `AUTHORISED` (s).
They are not interchangeable — comparing a status against `'AUTHORISED'` silently never
matches.


## Consent lifecycle

A consent is long-lived (typically 90 days UK / 180 days EEA, subject to institution and
to `accountRequest.expiresAt`), unlike the ~10-minute authorisation window in step 1.

- [GET /consents/{consentId}](https://docs.yapily.com/api-reference/consents/get-consent.md) — current state of an existing consent
- [POST /consents/{consentId}/extend](https://docs.yapily.com/api-reference/consents/extend-consent.md) — extend before it lapses, where supported
- [DELETE /consents/{consentId}](https://docs.yapily.com/api-reference/consents/delete-consent.md) — revoke when the user disconnects their bank

**Health checks must ask Yapily, not just your database.** Stored fields go stale: a user can
revoke access at their bank and Yapily may still report `AUTHORIZED`, and expiry or
reconfirmation dates can move. Call `GET /consents/{consentId}` and read the live Consent fields:
`status`, `expiresAt`, `reconfirmBy`, `lastConfirmedAt`, `isDeletedByInstitution`. Treat anything
other than `AUTHORIZED` as not usable, and flag `reconfirmBy` approaching. You can cache the
result, but refresh it on a schedule or before acting on it.

**UK reconfirmation:** after the user explicitly confirms they want to keep sharing data, call
`POST /consents/{consentId}/extend` with `lastConfirmedAt` set to when they confirmed (not in
the future). This needs no bank redirect. If the institution has not implemented reconfirmation,
the consent moves to `AWAITING_RE_AUTHORIZATION` and the user must go back through the bank.

Expired or revoked consents return an error on data endpoints. A `403` on an `AUTHORIZED` consent
usually means it was revoked at the bank. Detect that, mark the connection stale, and send the user
through a fresh consent request — a stored token cannot be refreshed in place. A `401` can be
either a consent problem or your own Basic-auth credentials failing (error code `13001`/`13003`).
Check `error.issues[].code` before asking the user to reconnect.

## Gotchas

- **`authorisationExpiresAt` ≠ consent lifetime.** Ten minutes to authorise; months of
  validity afterwards.
- **The callback gives you an id, not a token.** You must call the GET endpoint.
- **`data.status`, not `consentStatus`.** The field is `status`; `consentStatus` does not
  exist in the API.
- **`consent` header, not `Authorization`.** The token goes in its own header, and Basic
  auth stays.
- **Treat `consentToken` as a credential.** Encrypt at rest, never log it, never send it
  to the browser.
- **Not every institution supports every feature.** Request a narrow `featureScope` and
  handle a feature being unavailable.
- **Sandbox authorises instantly; real banks do not.** Test with realistic timings.
- **Application scoping**: Application credentials are scoped for Hosted Pages, Direct API, or both. New applications have Hosted Pages scope only.
  Features that need Direct API scope, such as bulk, scheduled, periodic, and international payments, return a 401 error
  until this scope is enabled. [Contact support](https://docs.yapily.com/resources/support.md) to enable Direct API scope
  for your application. See [Hosted Pages vs Direct API feature availability](https://docs.yapily.com/concepts/hosted-vs-api.md) for the full list.
## Verification checklist

- [ ] Application ID and Secret from env, HTTP Basic, no literals in code
- [ ] Every Yapily request sends `User-Agent: yapily-agent-plugin/1.0.0 (yapily-data-hosted)`
- [ ] [POST /hosted/consent-requests](https://docs.yapily.com/api-reference/hosted-consent-pages/create-hosted-consent-request.md) with `institutionCountryCode` and a user identifier
- [ ] User redirected to `data.hostedUrl`; `redirectUrl` only ever sent in the request body
- [ ] Callback reads `consentRequestId`, then calls [GET /hosted/consent-requests/{consentRequestId}](https://docs.yapily.com/api-reference/hosted-consent-pages/get-hosted-consent-request.md)
- [ ] `data.status` checked for `AUTHORIZED` (z) before any data call
- [ ] `FAILED` and `REVOKED` handled as terminal; anything other than AUTHORIZED not treated as usable
- [ ] `consentToken` sent in the `consent` header, stored encrypted, never logged
- [ ] Create body has `applicationUserId` or `userId`; `featureScope` inside `accountRequest` with real `FeatureEnum` names
- [ ] Ownership check accepts the identifier you sent (`applicationUserId` or `userId`)
- [ ] `consentId` stored so the consent can be extended, inspected or revoked
- [ ] Health check calls `GET /consents/{consentId}`, not only stored fields
- [ ] Reconfirmation via `POST /consents/{consentId}/extend` with `lastConfirmedAt`
- [ ] Expiry/revocation (403 on data calls) detected and re-authorisation offered

## Resources

- Navigation: https://docs.yapily.com/llms.txt
- Hosted data tutorial: https://docs.yapily.com/tools-and-services/hosted-pages/payment-tutorial-hosted-data.md
- Data consent statuses: https://docs.yapily.com/tools-and-services/hosted-pages/data-consent-statuses.md
- Get accounts: https://docs.yapily.com/api-reference/financial-data/get-accounts.md
- Errors: https://docs.yapily.com/resources/errors.md
