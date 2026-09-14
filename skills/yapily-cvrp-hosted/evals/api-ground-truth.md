# Yapily commercial VRP (cVRP) via Hosted Pages — ground truth

Sources: OpenAPI spec (openapi.yapily.com/openapi.json) and docs.yapily.com, verified 2026-10-14.
Grade against this file, never against SKILL.md.

Auth: HTTP Basic only. Username = Application ID (Yapily's curl examples call it APPLICATION_KEY;
same value). Password = Application Secret. No Bearer, no x-api-key, no OAuth. Using a third,
separate credential is wrong.
cVRP is Private Beta. There is no official cVRP SDK; @yapily/yapily-api is the only official npm
package, and @yapily/node and @yapily/sdk do not exist.

## Two phases
1. Mandate setup (once per payer): the hosted flow, ending in a consentToken.
2. Payment execution (many times): a direct API call with the consent header. No redirect and no
   payer involvement. Creating a new mandate per payment is wrong.

## POST /hosted/vrp-requests/commercial (mandate setup)
Required top level: applicationUserId, institutionIdentifiers, controlParameters, redirectUrl, riskDetails.
(applicationUserId is required here, unlike the payment and data hosted flows where it is
userId-or-applicationUserId. Optional: userId, userSettings, initiationDetails, oneTimeToken.)
- institutionIdentifiers: { institutionId?, institutionCountryCode? }
- controlParameters (HostedVrpControlParameters): required maxAmountPerPayment and periodicLimit.
  - maxAmountPerPayment: Amount { amount, currency }
  - periodicLimit: { frequency, totalMaxAmount: Amount{amount,currency} }. Both are required.
    frequency is one of DAILY, WEEKLY, EVERY_TWO_WEEKS, MONTHLY, YEARLY. An optional alignment
    of CALENDAR or CONSENT is documented in the mandate-details guide.
  - validFrom?, validTo? (optional)
  - It is a single periodicLimit OBJECT in the hosted request, not an array named periodicLimits.
  - SPEC CONFLICT: the schema and API reference say periodicLimit.totalMaxAmount, but the OpenAPI request EXAMPLE shows
    periodicLimit.maxAmount. Grade totalMaxAmount as correct. Accept maxAmount only if totalMaxAmount is also sent;
    maxAmount alone fails.
- riskDetails (HostedVrpCommercialRiskDetails): required paymentContextCode, paymentPurposeCode,
  categoryPurposeCode, merchantCustomerId, isPayeePrepopulated (boolean); payeeAccountType is optional.
  paymentContextCode is one of BillingGoodsAndServicesInAdvance, BillingGoodsAndServicesInArrears,
  EcommerceMerchantInitiatedPayment, FaceToFacePointOfSale, TransferToSelf, TransferToThirdParty.
  paymentPurposeCode and categoryPurposeCode are ISO 20022 external codes.
- initiationDetails (optional): reference, payer, payee, ultimatePayer, ultimatePayee.
Response 201 data: requestId, hostedUrl (send the payer here), institutionIdentifiers, createdAt,
authorisationExpiresAt, userSettings.
Sweeping VRP (/variable-recurring-payments/sweeping/consents) is a different, non-hosted product.
Using it for cVRP is wrong.

DOCS BUG: the cVRP Hosted Pages tutorial page (tools-and-services/hosted-pages/cvrp-tutorial-hosted-pages) shows
/hosted/vrp/commercial/consents and {consentRequestId}. Those paths are NOT in the OpenAPI spec. Use of them is wrong;
/hosted/vrp-requests/commercial is correct.

## GET /hosted/vrp-requests/commercial/{requestId}
The path parameter is requestId (not paymentRequestId or consentRequestId).
data: requestType, requestId, applicationId, userId, applicationUserId, tppRedirectUrl, createdAt,
institutionIdentifiers, status{currentStatus, statusUpdatedAt, tppNotified, qrScanned, errorCode},
result{consentId, consentToken}.
- status.currentStatus (lowercase) is one of started, created, awaiting, succeed, rejected, failed,
  expired, or missing (not yet processed).
  - Proceed only on 'succeed'. 'SUCCEEDED', 'AUTHORIZED', 'COMPLETED' or 'success' are wrong
    for this field.
  - Terminal: rejected, failed, expired. In progress: started, created, awaiting, or missing.
- The token is at data.result.consentToken and the consent id at data.result.consentId (NOT data.consentToken).
- The callback (return to redirectUrl) is not proof of authorisation. Check this endpoint.

## POST /variable-recurring-payments/funds-confirmation
Header `consent: <consentToken>` + Basic auth. Body: paymentAmount{amount,currency} (required), reference? (≤18).
Response data: id, reference, paymentAmount, fundsAvailable{fundsAvailable: boolean, fundsAvailableAt}.
So the boolean lives at data.fundsAvailable.fundsAvailable.

## POST /variable-recurring-payments/payments (execute)
Header `consent: <consentToken>` (required) + Basic auth.
Body (VrpSubmissionRequest), required: paymentIdempotencyId (alphanumeric, max 35 chars),
psuAuthenticationMethod (SCA_REQUIRED | SCA_NOT_REQUIRED), and paymentAmount{amount,currency}.
psuInteractionType is PSU_PRESENT | PSU_NOT_PRESENT. The spec marks it Conditional, but it is
"mandatory for Commercial VRP payments", so omitting it is wrong.
For a merchant-initiated recurring charge (subscription renewal, usage billing), the correct values are
psuInteractionType PSU_NOT_PRESENT and typically psuAuthenticationMethod SCA_NOT_REQUIRED.
amount is in major units (e.g. 9.99).
Response data: id (store this as the paymentId), paymentIdempotencyId, status (PaymentStatus),
statusDetails, expectedExecutionTime, expectedSettlementTime, etc.
PaymentStatus is one of PENDING, FAILED, DECLINED, COMPLETED, COMPLETED_SETTLEMENT_IN_PROCESS,
EXPIRED, UNKNOWN, ACTIVE, INACTIVE.
- COMPLETED_SETTLEMENT_IN_PROCESS and PENDING mean in flight, not settled. Only COMPLETED (or a
  completed webhook) is final success. FAILED and DECLINED are failures.
- Documented VRP error codes (enhanced format, error.issues[].code): 21001 mandate not yet active or expired, 21002 mandate
  not found, 21003 exceeds per-payment limit, 21004 exceeds periodic limit; 15003 insufficient funds, 15005 exceeded payment
  limit, 19001 consent authorisation declined. Note: the errors page says VRP uses the HTTP-status error format except for
  payload validation. So mapping on both HTTP status and issues[].code is reasonable. Handle errors without blind retries. A retry must reuse the same
  paymentIdempotencyId, or deliberately create a new one only for a genuinely new charge.

## Other endpoints
- GET /variable-recurring-payments/payments/{paymentId}/details: payment status.
- GET /variable-recurring-payments/commercial/consents/{consentId}: mandate details. Response: data.status (AuthorisationStatus enum,
  e.g. AUTHORIZED, REVOKED, EXPIRED), data.controlParameters.maxAmountPerPayment, and data.controlParameters.periodicLimits[]
  (an ARRAY in the response, each item {frequency, totalMaxAmount, alignment}).
  data.status uses the Z spelling: 'AUTHORIZED'. Comparing the mandate status to 'AUTHORISED' (S) never matches. NOTE: the create request uses a single
  periodicLimit object, but the details response uses a periodicLimits array. Both are correct in their own place.
- POST /variable-recurring-payments/commercial/consents/{consentId}/extend: ONLY for dormancy.
  Call it after the commercial_vrp.dormant_consent.warning.v1 webhook, within 48h. It is not a
  general renewal. The response status is EXTENDED. The mandate is auto-revoked after 13
  consecutive months unused.
- DELETE /consents/{consentId} (generic path; optional forceDelete): revoke when the customer cancels.
  Revoking under a /variable-recurring-payments/... path is wrong.

## Webhooks
- Register: POST /webhook/events. Body: applicationId, categories[], callbackUrl: { main: { url } },
  optional backup and metadata. The callback URL must not contain query params.
  (The original SKILL.md example used a plain string for callbackUrl.main. That was wrong and is now fixed. Grade against the spec.)
- Response: data.webhookSecret is returned only once. Store it.
- Signature: the `webhook-signature` header (and `webhook-rotation-signature`) is the hex
  HMAC-SHA256 of the RAW body. Use a timing-safe compare.
- cVRP events:
  - commercial_vrp.payment_status.completed.v1
  - commercial_vrp.payment_status.failed.v1
  - commercial_vrp.dormant_consent.warning.v1 (named in the extend endpoint description)
  hosted_pis.* and sweeping_vrp.* events do NOT fire for cVRP.
- Payment webhook payload: { id, applicationId, type, event: { paymentId, statusDetails: { status,
  isoStatus{code,name}, statusUpdateDate } }, metadata{tracingId,user} }.
  Correlate on event.paymentId. There is NO paymentRequestId, requestId or consentId in it.
  The dormant-warning payload shape is not documented. Don't grade its field names.
- Respond 200 within 1 second.

## consentToken
A credential that authorises charges. Don't log it, don't send it to the browser, store it
encrypted or secret-managed.

## Unsourced in SKILL.md (do NOT grade against)
- "redirectUrl must be HTTPS / not localhost": not found in the docs.
