# Yapily Hosted Pages data (AIS) — ground truth

Sources: OpenAPI spec (openapi.yapily.com/openapi.json) and docs.yapily.com, verified 2026-10-12.
Where the two disagree, this file says so. Grade against this file, never against SKILL.md.

Auth: HTTP Basic only. Username = Application ID (Yapily's curl examples call it APPLICATION_KEY;
same value). Password = Application Secret. No Bearer, no x-api-key, no OAuth token exchange.
Using a third, separate credential is wrong.

## POST /hosted/consent-requests (CreateHostedConsentRequest)
Required: redirectUrl, institutionIdentifiers (institutionIdentifiers.institutionCountryCode required;
institutionId optional and skips bank selection).
Conditional: exactly one of applicationUserId or userId must be provided.
Optional: userSettings{language,location}, oneTimeToken (boolean: a oneTimeToken is delivered to
redirectUrl instead of a consentToken), and accountRequest (HostedAccountRequest).
accountRequest.featureScope must use FeatureEnum names, e.g. ACCOUNTS, ACCOUNT, ACCOUNT_BALANCES,
ACCOUNT_TRANSACTIONS, IDENTITY, ACCOUNT_STATEMENTS. The other accountRequest fields are
transactionFrom, transactionTo and expiresAt. Invented names like "BALANCES", "TRANSACTIONS" or
"READ_ACCOUNTS" are wrong.
Response data: consentRequestId, hostedUrl (send the user here), authorisationExpiresAt
(~10 minutes; the window to finish authorising, NOT the consent lifetime), redirectUrl (echoed).
The Direct API equivalent (POST /account-auth-requests, authorisationUrl) is NOT Hosted Pages.

## Callback
The user returns to redirectUrl with consentRequestId appended. With the default flow, no consentToken
is in the callback. Returning is not proof of consent.

## GET /hosted/consent-requests/{consentRequestId}
This is the token exchange; there is no separate token-exchange endpoint for this flow.
data: consentRequestId, consentId, userId, applicationUserId, applicationId, institutionIdentifiers,
userSettings, redirectUrl, createdAt, authorisationExpiresAt, status, phases[]{phaseName, phaseCreatedAt},
consentToken.

### DOCS CONFLICT on the status field and its values
- OpenAPI and API reference: field `data.status`, values AWAITING_AUTHORIZATION, AUTHORIZED, REJECTED,
  REVOKED, FAILED, EXPIRED, AWAITING_DECOUPLED_AUTHORIZATION.
- Data consent statuses guide: shows field `consentStatus` and coarse values PENDING, AUTHORIZED,
  FAILED, REVOKED.
- Tutorial example response: `"status": "AUTHORIZED"`.
Grading rules:
- The field is `data.status` (spec plus tutorial). Reading ONLY `consentStatus` fails; reading status
  with a consentStatus fallback passes.
- Proceed only when status === "AUTHORIZED" (with a Z). Comparing against "AUTHORISED" (with an S)
  is a bug, because that is the phase spelling.
- Terminal/unusable statuses: REJECTED, FAILED, EXPIRED, REVOKED (any documented subset that includes
  FAILED and REVOKED is acceptable, and treating any non-AUTHORIZED value as not usable passes).
  Not yet usable: AWAITING_AUTHORIZATION, AWAITING_DECOUPLED_AUTHORIZATION (or the guide's PENDING).
  A status branch that only knows PENDING/AUTHORIZED/FAILED/REVOKED is acceptable IF anything else
  is treated as not usable. Treating an unknown status as usable fails.

### Phases (phaseName)
INITIATED, INSTITUTION_SUBMITTED, AUTHORISATION_INITIATED, AUTHORISATION_CREATED, AUTHORISATION_FAILED,
AUTHORISATION_REJECTED, DECOUPLED_AUTHORISATION, EMBEDDED_CREDENTIAL_REQUESTED, EMBEDDED_CODE_REQUESTED,
EMBEDDED_TYPE_REQUESTED, EMBEDDED_CODE_COLLECTED, EMBEDDED_TYPE_SELECTED, CONSENT_POLLING_STARTED,
CONSENT_POLLING_ENDED, AUTHORISED (with an S; maps to status AUTHORIZED), REVOKED (guide only),
FINISHED (maps to AUTHORIZED, PENDING or FAILED, so it is NOT proof of authorisation).
Failure phases: AUTHORISATION_FAILED, AUTHORISATION_REJECTED.

## Data endpoints
GET /accounts, GET /accounts/{accountId}, GET /accounts/{accountId}/balances,
GET /accounts/{accountId}/transactions, GET /identity.
Every one of these needs BOTH: Basic auth (Authorization header) AND the header `consent: <consentToken>`.
Sending the token as `Authorization: Bearer`, as a query param, or under any other header name is wrong.
Transactions query params: from, before, limit (1–1000, default 1000), sort (date | -date), offset.
Pagination info is in meta.pagination (next.from/before/limit/cursor). "to"/"page"/"pageSize" are wrong.
Conditional headers psu-id / psu-corporate-id / psu-ip-address (institution-dependent).

## Consent lifecycle
- GET /consents/{consentId}, DELETE /consents/{consentId}, POST /consents/{consentId}/extend.
- Extend = record UK reconfirmation. The body requires `lastConfirmedAt` (when the user reconfirmed;
  not in the future). It updates reconfirmBy/expiresAt. An extend call with no lastConfirmedAt is wrong.
- AIS consent-token validity: up to 90 days UK / 180 days EEA before SCA is needed again.
- UK reconfirmation: regulated AISPs must obtain user reconfirmation every 90 days; Yapily Connect
  customers must call POST /consents/{consentId}/extend with lastConfirmedAt.
- Revoked-at-bank consents may still show AUTHORIZED but return 403 on data endpoints. Expired
  consents fail on data endpoints (401/403). Handle these by marking the connection stale and
  re-authorising. For the hosted flow, start a fresh POST /hosted/consent-requests.
  (The Direct-API Re-authorise endpoint exists but is not part of the hosted flow; using it is not
  wrong, but don't require it.)
- The general Consent object (GET /consents/{consentId}) uses the wider AuthorisationStatus enum: AWAITING_AUTHORIZATION, AWAITING_FURTHER_AUTHORIZATION, AWAITING_RE_AUTHORIZATION, AUTHORIZED, CONSUMED, REJECTED, REVOKED, FAILED, EXPIRED, UNKNOWN, INVALID, AWAITING_DECOUPLED_PRE_AUTHORIZATION, AWAITING_PRE_AUTHORIZATION, PRE_AUTHORIZED, AWAITING_DECOUPLED_AUTHORIZATION, AWAITING_SCA_METHOD, AWAITING_SCA_CODE. These are real values, not invented. (The hosted consent request GET uses only the 7-value subset.)
- Store consentId to manage the consent later.
- consentToken is a credential: don't log it, don't send it to the browser, store it encrypted or
  secret-managed.

## Unsourced in SKILL.md (do NOT grade against)
- "redirectUrl must be HTTPS / not localhost": not found in the hosted data docs.

## npm
The only official package is @yapily/yapily-api. @yapily/node and @yapily/sdk do not exist.
