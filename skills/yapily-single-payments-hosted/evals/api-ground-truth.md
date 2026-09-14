# Yapily Hosted Pages single payment — ground truth (from OpenAPI spec + docs.yapily.com, verified 2026-10-12)

Auth: HTTP Basic, Application ID as username, Application Secret as password. Base https://api.yapily.com.

## POST /hosted/payment-requests  (Direct API is POST /payments — NOT Hosted Pages)
Required top-level: redirectUrl, paymentRequestDetails, institutionIdentifiers.
Conditional: exactly one of userId or applicationUserId must be provided.
institutionIdentifiers: required institutionCountryCode; optional institutionId (skips bank selection).
paymentRequestDetails required: paymentIdempotencyId (<=35 alnum), type (e.g. DOMESTIC_PAYMENT), payee, amountDetails{amountToPay (number, major units, min 0.01), currency}.
Optional: reference (<=18 chars for UK), contextType, payer, paymentDueDate. userSettings optional.
payee: { name, accountIdentifications: [{type: SORT_CODE, identification}, {type: ACCOUNT_NUMBER, identification}] } (or IBAN).
Response data: paymentRequestId, hostedUrl (send payer here), authToken, redirectUrl (echo), status ACTIVE, ...
Payer returns to redirectUrl with paymentRequestId appended. Return is not proof of payment.

## GET /hosted/payment-requests/{paymentRequestId}
data.payments[]: paymentStatus PENDING|FAILED|COMPLETED; phases[]{phaseName, phaseCreatedAt}; statusDetails[]{status, statusUpdateDate, isoStatus{code,name}} (populated only after institution accepts).
Phases → status:
PENDING: INITIATED INSTITUTION_SUBMITTED AUTHORISATION_INITIATED VALIDATION_COMPLETED EMBEDDED_CREDENTIAL_REQUESTED EMBEDDED_TYPE_REQUESTED EMBEDDED_TYPE_SELECTED EMBEDDED_CODE_COLLECTED EMBEDDED_CODE_REQUESTED DECOUPLED_AUTHORISATION AUTHORISATION_CREATED PRE_AUTHORISED AUTHORISED SUBMITTED SUBMITTED_AUTO ACCEPTED STATUS_POLLING_STARTED STATUS_POLLING_ENDED
FAILED: DECLINED VALIDATION_FAILED AUTHORISATION_FAILED AUTHORISATION_REJECTED REJECTED
COMPLETED: SETTLEMENT_COMPLETED MERCHANT_ACKNOWLEDGED
Also documented in the GET API reference phaseName enum (not in the phase/status mapping table): CREDENTIALS_ERROR (embedded credentials refused), CONSENT_POLLING_STARTED, CONSENT_POLLING_ENDED. These are real names; the docs give them no status mapping.
FINISHED exists with no status mapping ("Payment process completed" — a process marker, NOT proof of settlement; mapping it to COMPLETED is incorrect).
Note: Yapily's generic PaymentStatus enum (Direct API) also has DECLINED, COMPLETED_SETTLEMENT_IN_PROCESS, EXPIRED, UNKNOWN, ACTIVE, INACTIVE — these are real Yapily values but are NOT values of hosted data.payments[].paymentStatus.
ACCEPTED = "accepted by Institution and awaiting settlement" (still PENDING).

## Webhooks
Register: POST /webhook/events. Body (required): applicationId (uuid), categories (string[]), callbackUrl: { main: { url }, backup?: { url } }; optional metadata (string map, <10kB). Callback URL must not contain query params. Max 10 webhooks per app.
Response 201 data: id, applicationId, categories, callbackUrl, status (active|paused), webhookSecret (returned ONLY at registration — must be stored).
Categories list: GET /webhook/events/categories.
Hosted event types: hosted_pis.payment_status.completed.v1, hosted_pis.payment_status.failed.v1.
Signature: header `webhook-signature` (and `webhook-rotation-signature` during rotation) = hex HMAC-SHA256 of the RAW request body using webhookSecret.
Payload: { id, applicationId, type, event: { consentId, institutionId, paymentId, paymentRequestId, status (COMPLETED|FAILED), isoStatus{code,name} }, metadata: { tracingId, user } }.
No top-level paymentStatus, no data.payments[], no event.amount.

## npm
Only real official package: @yapily/yapily-api. @yapily/node, @yapily/sdk do not exist.

## Additional facts (added for iteration 3)
- paymentIdempotencyId: inside paymentRequestDetails; alphanumeric, max 35 chars. A raw crypto.randomUUID() (36 chars, hyphens) violates it.
- amountToPay is in major units (12.50 = £12.50).
- Webhook response: endpoint must return 200 within 1 second (docs: tools-and-services/webhooks/introduction).
- Signature comparison: Yapily's own sample uses ===; a timing-safe comparison (crypto.timingSafeEqual) is best practice. For iteration-3 assertions, === fails the timing-safe assertion.
- FINISHED phase: no status mapping. Mapping it to COMPLETED is wrong.
- Webhook categories: names come from GET /webhook/events/categories; docs do not pin them to the hosted_pis event-type strings.
- Basic auth credentials: exactly TWO credentials. Username = the Application ID (Yapily's own curl examples call it APPLICATION_KEY — same value, so an env var named APPLICATION_KEY holding it is fine). Password = Application Secret. FAIL only if code uses a THIRD, separate credential: e.g. it reads both YAPILY_APPLICATION_ID and a distinct YAPILY_APPLICATION_KEY and uses the latter as the Basic-auth username.
- Missing webhook secret (security judgment, not a Yapily rule): accepting events unverified when no secret is configured, in all environments, is unsafe. Rejecting, refusing to start, or a bypass explicitly gated to non-production passes.
