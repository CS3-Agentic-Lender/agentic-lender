# AL API Design

| | |
|---|---|
| Scope | How the AL APIs are built: the two services, authentication, security, rate limiting, endpoints and responses |
| Version | 1.0 |
| Date | October 2026 |
| Owners | al-ai: Nic. al-core: Nic and Dumi |

## 1. Overview

AL (Agentic Lender) processes mortgage and HELOC applications. Borrowers use the iOS app; brokers and bank underwriters use the web portal. Both connect to one backend.

The backend is **two Python FastAPI services** behind one host. al-ai runs valuation, affordability and the AI committee. al-core manages applications, decisions, the ledger, payments and messages. Firebase (Firestore and Auth) stores the data.

- Clients **read Firestore directly** and listen for changes.
- Every **write goes through an API**.
- Each API call includes a **Firebase ID token**. Its `role` claim sets the caller's permissions.
- Submitting an application **starts the AI review by itself**.

![System overview](diagrams/01-system-overview.png)

*Figure 1. System overview.*

## 2. Two-service design

| | al-ai | al-core |
|---|---|---|
| Path | `/ai/*` | `/core/*` |
| Owner | Nic | Nic and Dumi |
| Does | Values property, checks affordability, runs the AI committee and portfolio stress tests | Manages users, applications, decisions, the ledger, payments and messages |
| Heavy work | Saved ML model and LLM calls, which can take minutes | Calls to contracts and Stripe |
| Calls out to | ECB, Serper, Gemini, Groq, Ollama (local) or Bedrock (AWS) | Stripe and the smart contracts |

Both services use the Admin SDK to read and write Firestore.

**Why two services.** An AI committee run may take minutes. If it shared a service with payments and sign-off, a busy queue could hold up a Stripe webhook or an underwriter. Separate services keep AI work apart from the core API. Each can scale and deploy on its own.

**How traffic is split.** Clients use one host. The load balancer sends `/ai/*` requests to al-ai and `/core/*` requests to al-core. Each service runs in a separate container. The deployment doc explains the AWS setup.

![Two channels](diagrams/06-two-channels.png)

*Figure 2. Two channels, one host.*

## 3. Reads, writes and data

**Reads** go directly to Firestore. The client sends the user's ID token, then Firestore rules limit which documents the user can see. Live listeners update the screen when data changes, so clients do not poll.

**Writes** pass through an API. Firestore rules prevent clients from writing. The service checks the token, role, ownership, fields and current status before it writes through the Admin SDK. Clients cannot bypass a step or set their own `status`.

**The AI review is asynchronous.** The borrower calls `POST /core/applications/{id}/submit` and receives a response while the review runs. al-ai watches Firestore for `status` `Applied`, claims the application in a transaction and runs the committee once. The app tracks progress through live listeners on `status` and `aiRunStatus`. The request does not wait for the review.

| Collection | Who reads it | What it holds |
|---|---|---|
| `users/{uid}` | That user, underwriters, admins | Profile and chosen broker |
| `applications/{id}` | The borrower, the assigned broker, underwriters, admins | Status, `aiRunStatus`, loan type, loan terms, LTV, DTI, approval likelihood, decision, loan note |
| `applications/{id}/review/underwriting` | The assigned broker, underwriters, admins | Risk tier (A to D), DTI breakdown, valuation detail |
| `applications/{id}/audit/record` | The assigned broker, underwriters, admins | The audit record behind the audit hash, written at mint |
| `ai_runs` | The assigned broker, underwriters, admins | One record per committee run: its outcome and conditions |
| `ai_calls` | Underwriters and admins only | One record per AI call (prompts, replies, tokens): the lender's working, so not shown to brokers |
| `applications/{id}/messages` | The borrower, the assigned broker, underwriters, admins | The message thread. Each message has a `read` flag, which `.../messages/read` sets |
| `support_requests/{id}` | The borrower who sent it, admins | A support request from `POST /core/support-requests`. An admin closes it with `POST /core/admin/support-requests/{reference}/close` and reopens it with `…/reopen` |
| `support_requests/{id}/notes/{noteId}` | Admins only, never the sender | Staff comments on a request, from `POST /core/admin/support-requests/{reference}/notes` |
| `reviews/{uid}` | That borrower, admins | One review per borrower, replaced by `PUT /core/reviews/me` |
| `users/{uid}/saved_checks/{id}` | That user | A saved property check |
| `admin_actions` | Admins only | One record per admin change: who, what, which account or request, when |

Admins read the business and write nothing directly, like every other client: their changes go through al-core (AL-339).

The EUR 150 appraisal fee has no collection of its own: the webhook sets `feeStatus` and `feeIntentId` on the application.

Firestore grants access one document at a time. Underwriter-only details therefore live in a separate `review/underwriting` document, hidden from borrowers.

**Audit hash.** At mint, al-core builds one JSON audit record from the stored decision, review and `ai_calls` documents, using the shared hash function: the application id, the decision, the risk tier, the credit memo, the underwriter's id, the sign-off time, and every `ai_calls` id for the run with the SHA-256 of that call's document. Every field is a string or a whole number, and the sign-off time is an ISO 8601 UTC string, because a Firestore timestamp read back does not hash the same. The record is turned into text with sorted keys and no spaces (`json.dumps(record, sort_keys=True, separators=(",", ":"))`), and the SHA-256 of that text is the audit hash. The function is shared by al-ai and al-core, so they always get the same hash. al-core stores the full record at `audit/record` and the hash on-chain, once per application. To check a loan, hash the stored record again and compare it with the on-chain value. Declined applications have no audit record.

## 4. Authentication

1. The user signs in to Firebase Auth with email and password or with Google.
2. Firebase issues an **ID token** that expires after 1 hour. The SDK refreshes it. It contains the user id and a `role` claim (`borrower`, `broker` or `underwriter`).
3. Every API request from the client includes `Authorization: Bearer <token>`.
4. The service uses the Admin SDK to check the token's signature, expiry and revocation. It reads the role and confirms the caller owns the resource or has permission to act on it.

`POST /core/me` sets the role at sign-up. The service never accepts it from a request body. Only borrowers can sign up this way. Broker and underwriter accounts cannot sign themselves up: they come from the seed data locally, or an admin script that sets the `role` claim for deployed accounts. After `POST /core/me` the client must refresh its ID token (`getIdToken(true)`), because the old token does not yet carry the `role` claim.

![Sign in and token](diagrams/07-auth-sequence.png)

*Figure 3. Sign in and token.*

| Role | Can do |
|---|---|
| Borrower | Work only on their own applications: edit a draft, submit, pay the fee, message, save checks |
| Broker | Read and message on applications where they are the assigned broker |
| Underwriter | See every application, re-run the AI review, approve or decline, mint the loan note, run the stress tests |

Two calls skip Firebase tokens. Stripe's signature verifies the webhook; the load balancer can access the open health checks.

## 5. Security

| Control | What it does |
|---|---|
| HTTPS only | Tokens and personal data travel encrypted. Plain HTTP is limited to localhost. |
| Read-only Firestore rules | Even a modified client cannot write a status, decision or loan note directly to the database. |
| Role and ownership checks | Each endpoint checks the caller's role and ownership. Borrowers cannot access another borrower's application. |
| Input validation | Typed models validate each request body. An invalid value returns `422` and names the field. |
| Service account key | The key stays on the servers. App Firebase config is public and does not grant access by itself. |
| Secrets | Local secrets go in `.env`; deployed secrets go in AWS Secrets Manager. They never enter the repo or logs. Every commit is scanned. |
| CORS | Only the portal's origin can call the APIs: `http://localhost:5173` locally, and `https://agentic-lender.com` on AWS. Tokens use a header, so the APIs do not use cookies. |
| Stripe webhook | Stripe's signature is checked against the raw body. The fee is paid only when the payment succeeded and its intent id matches the stored id, amount EUR 150 and currency `eur`. |
| No personal data on chain | The ledger stores the terms, a public id and a hash. It stores no identifying details. |
| Safe errors | Errors expose no stack trace, key or another user's data. The request id links to details in the logs. |

## 6. Rate limiting

Rate limits cap traffic and spending. Requests to an AI service can start paid LLM calls, so abuse can raise costs and slow the service.

- A web application firewall (WAF) protects both services before traffic reaches the load balancer.
- The limit is **300 requests per 5 minutes per IP address**. For `POST /core/me`, it is **20 requests per minute per IP address** to curb sign-up abuse.
- AWS managed WAF rules block common attacks.
- A blocked request returns `429` or `403` with a `Retry-After` header. WAF may return plain text, so clients treat non-JSON errors as general failures and wait for `Retry-After` before retrying.
- Only an underwriter can rerun the committee. If a run is already `running`, another request returns `409`. The system starts the first review without a client call.

## 7. Endpoints

All endpoints below use the same host: `http://localhost:8000` on a laptop (the local gateway in `docker-compose.yml`). Use this until the first deploy. `https://api.agentic-lender.com` is the planned deployed address, set up in Sprint 3, and it does not point at anything yet. The generated request and response models at `/ai/docs` and `/core/docs` define each field.

**al-ai** (`/ai/*`)

| Endpoint | Who | What it does |
|---|---|---|
| `GET /ai/valuation/options` | Any signed-in role | List supported counties, property types and BER values |
| `POST /ai/valuation` | Any signed-in role | Estimate a house value, compare an optional asking price and show each feature's effect. With `loan_type: "heloc"` plus `existing_mortgage_balance_eur` and `loan_amount_eur` (the credit limit), it also returns `combined_ltv` (what is owed plus the limit, over the estimate) and takes no asking price. The home value always comes from the model, never from the request |
| `POST /ai/affordability` | Any signed-in role | Calculate the maximum mortgage and price plus repayments from income, debts and deposit. With `loan_type: "heloc"`, the largest credit line against a home the borrower owns (80% of the model's value of the home, minus what is still owed), with the line fully drawn repaid at the benchmark rate and at +2 points. The home value comes from the model, never from the request |
| `POST /ai/committee/runs` | Underwriter | Re-run an AI review whose last run failed or is stale (still `running` after 10 minutes) |
| `POST /ai/portfolio/rate-shock` | Underwriter | Measure an interest rate shock across the active portfolio |
| `POST /ai/portfolio/downturn` | Underwriter | Measure a house price drop across the active portfolio |
| `GET /ai/health` | Open | Report whether the service is running |

**al-core** (`/core/*`)

| Endpoint | Who | What it does |
|---|---|---|
| `POST /core/me` | New user | Create a profile and assign its role |
| `GET /core/me`, `PUT /core/me/broker` | Any role, borrower | View the profile and let a borrower select a broker |
| `GET /core/brokers` | Any role | List the brokers a borrower can choose: uid, name and firm only |
| `POST /core/applications` | Borrower | Start an application draft |
| `PATCH /core/applications/{id}` | The owner | Change a draft. The loan term (`term_years`) is a whole number from 5 to 35 on create, edit and submit; anything else is `422` naming `term_years` |
| `POST /core/applications/{id}/submit` | The owner | Validate the draft and change its status to `Applied` |
| `POST /core/applications/{id}/decision` | Underwriter | Record an approval or decline and its reason |
| `POST /core/applications/{id}/mint` | Underwriter | Create the loan note and store its audit hash |
| `POST /core/applications/{id}/close` | Underwriter | Mark a funded or declined application closed |
| `GET /core/applications/{id}/audit-pack` | Underwriter, assigned broker | Return the audit record once the loan note exists |
| `GET /core/applications/{id}/chain-decode` | Underwriter, assigned broker | Read the audit hash `store` and loan note `mint` transactions back from the chain, decoded with the contracts' ABIs, with what `recordOf` and `noteOf` hold now and the audit record with its check. `502` if the chain can't be read, `503` with no chain settings. Full shape in `al-core/README.md` |
| `POST /core/applications/{id}/fee-intent` | The owner | Create a Stripe test payment for EUR 150 for an application that is Applied or AI Deliberated. No body. Returns `client_secret`, `payment_intent_id` and `amount_eur` (150), and saves the intent id with `feeStatus` `unpaid`. Asking again returns the same intent. A Draft, a decided application or one already paid is `409` |
| `POST /core/webhooks/stripe` | Stripe | Record that the fee was paid: sets `feeStatus` `paid`, `feePaidAt` and `fastTrack` `true` in one write. `400` when Stripe's signature is missing or wrong |
| `POST /core/applications/{id}/messages`, `.../messages/read` | Borrower, broker, underwriter on that application | Send a message or mark messages as read |
| `POST /core/support-requests`, `PUT /core/reviews/me` | Borrower | Submit a support request or a review |
| `POST /core/admin/support-requests/{reference}/close` | Admin | Close a support request: sets `status` `closed`, `closedAt` and `closedBy`, and logs it in `admin_actions` (`close_support_request`), in one write. Optional body `{"resolution": "…"}`, up to 2000 characters, stored as `resolution` and copied into the log record's `details`; blank or no body closes without one. Returns the request (`closed_at`, `closed_by`, `resolution`). Closing a closed request is `200` and changes and logs nothing. An unknown reference is `404`, a resolution over 2000 characters `422` |
| `POST /core/admin/support-requests/{reference}/reopen` | Admin | Reopen a closed request: sets `status` `open`, removes `closedAt`, `closedBy` and `resolution`, keeps the notes, and logs `reopen_support_request`, in one write. No body. Returns the request. Reopening an open request is `200` and changes and logs nothing. An unknown reference is `404` |
| `POST /core/admin/support-requests/{reference}/notes` | Admin | Add a staff note to an open request: body `{"text": "…"}`, 1 to 2000 characters after trimming. Stores it at `support_requests/{reference}/notes/{id}` and logs `comment_support_request` (`details.noteId`), in one write. `201` with `{id, author_uid, text, created_at}`. The portal reads the thread from Firestore; the API never returns notes to the sender. A resolved (closed) request is `409` `CONFLICT` "This request is resolved. Reopen it to add a note." and writes nothing; the status is read in the same transaction as the write, so a close that lands first also gives the `409`. An unknown reference is `404`, an empty or long note `422` |
| `POST /core/saved-checks`, `DELETE /core/saved-checks/{id}` | Borrower | Add or remove a saved property check |
| `GET /core/health` | Open | Report whether the service is running |

## 8. Requests and responses

**Format.** Requests and responses use JSON. API fields use `snake_case`; Firestore fields use `camelCase`. Each service converts between the two. Money is a euro amount, never cents, in a field ending `_eur`. Percentage fields end in `_pct` and use numbers (`4.0` means 4%). Timestamps are ISO 8601 UTC strings and ids are strings.

**Success.** Reads and updates return `200`; creates return `201`. Every response includes an `X-Request-ID` header. This example shows `POST /ai/valuation` for a Cork house listed at EUR 380,000:

```json
{
  "estimate_eur": 371800,
  "display_estimate_eur": 372000,
  "basis": "2024 asking-price estimate",
  "support_warnings": [],
  "model_version": "v2",
  "schema_version": "1",
  "asking_price_gap": 0.0221,
  "price_needs_review": false,
  "combined_ltv": null,
  "baseline_eur": 312000,
  "contributions": [
    { "feature": "floor_area", "value": 98, "eur": 31200 },
    { "feature": "county", "value": "Cork", "eur": 18500 },
    { "feature": "bedrooms", "value": 3, "eur": 9800 },
    { "feature": "eircode_area", "value": "T12", "eur": 6200 },
    { "feature": "property_type", "value": "Semi-D", "eur": -4600 },
    { "feature": "ber", "value": "C", "eur": -1300 }
  ]
}
```

Adding the contributions to the baseline gives the estimate. There is one contribution for each of the six inputs, biggest first by size (ignoring the sign), and `eircode_area` is the routing key (the first three characters of the Eircode). `model_version` is the version of the saved model (`v2`). **Everything in this response is an estimate of a 2024 asking price, not a verified valuation, and anything that shows it must say so.**

If the estimate works but its breakdown cannot be worked out, the call still returns `200` with the estimate. `baseline_eur` and `contributions` are then both null (always together, never just one) and `support_warnings` has the line "The breakdown of this estimate isn't available right now." A client should hide the breakdown when either is null. If the estimate itself fails the call returns `503` as before.

**Errors.** All errors use this shape:

```json
{
  "error": {
    "code": "INVALID_FIELD",
    "message": "floor_area_m2 must be greater than 0",
    "field": "floor_area_m2",
    "request_id": "6f1c1e0a-3a52-4c0b-9b1e-7a2c53f1d9a4"
  }
}
```

| Status | Code | Meaning |
|---|---|---|
| 400 | `BAD_REQUEST` | The call is not what the endpoint can accept at all, such as a Stripe webhook with no valid signature |
| 401 | `UNAUTHENTICATED` | The token is missing, expired or invalid |
| 403 | `FORBIDDEN` | The token is valid, but the role is not allowed to call this endpoint |
| 404 | `NOT_FOUND` | The resource is missing, or it belongs to someone else. The API gives the same answer for both, so it never reveals that another borrower's application exists |
| 409 | `CONFLICT` | The current status blocks the action or it has already happened |
| 422 | `INVALID_FIELD` | A value failed validation; `field` identifies it |
| 503 | `UPSTREAM_UNAVAILABLE` | ECB, an LLM provider, the chain or Stripe cannot respond |
| 500 | `INTERNAL` | The service failed while handling the request |

Endpoints do not substitute made-up numbers when something fails. A missing or stale ECB rate causes the request to fail.

**Repeating a call.** Submit, decision, mint, close, rerun and fee-intent requests can be repeated safely. The API returns the same result or `409` if the current state blocks the action. Mint creates only one loan note.

**Underwriter calls.** Examples for the portal. Every call needs the underwriter's ID token. A repeat of the same call returns the same body, or `409` if the status blocks it.

`POST /core/applications/{id}/decision` (`outcome` is `approved` or `declined`; `reason` is optional):

```json
{ "outcome": "approved", "reason": "Low LTV and DTI within limits" }
```

```json
{
  "application_id": "app-deliberated",
  "status": "Underwriter Approved",
  "decision": {
    "outcome": "approved",
    "underwriter_id": "underwriter1",
    "decided_at": "2026-09-30T14:00:00Z",
    "reason": "Low LTV and DTI within limits"
  }
}
```

`POST /core/applications/{id}/mint` has no body and returns `201`. It works only on `Underwriter Approved` and moves the status to `Funded`:

```json
{
  "application_id": "app-approved",
  "status": "Funded",
  "loan_note": {
    "token_id": "4",
    "contract_address": "0x0000000000000000000000000000000000000000",
    "tx_hash": "0x9a1f...",
    "audit_hash": "3b7c...",
    "minted_at": "2026-09-30T14:30:00Z"
  }
}
```

`POST /core/applications/{id}/close` has no body and returns `200`, whether the application is closed now or was before (calling it again sends no transaction and returns the same body). It works on `Funded` and `Declined` and moves the status to `Closed`. A `Funded` one has its loan note closed on the chain first, and the response shows when and how:

```json
{
  "application_id": "app-approved",
  "status": "Closed",
  "loan_note": {
    "token_id": "4",
    "contract_address": "0x0000000000000000000000000000000000000000",
    "tx_hash": "0x9a1f...",
    "audit_hash": "3b7c...",
    "minted_at": "2026-09-30T14:30:00Z",
    "closed_at": "2026-12-01T09:00:00Z",
    "close_tx_hash": "0x4d2e..."
  }
}
```

A `Declined` application has no loan note, so its `loan_note` is `null` and no chain call is made. Any other status is `409`, a `Funded` application with no loan note is `409`, and a chain that is down or refuses is `502` and leaves the application `Funded` so the call can be repeated.

`POST /ai/committee/runs` takes the application id, returns `201` and runs in the background. Watch `aiRunStatus` on the application for the result:

```json
{ "application_id": "app-deliberated" }
```

```json
{ "run_id": "run-app-deliberated-2", "application_id": "app-deliberated", "status": "running", "trigger": "rerun" }
```

An unknown application is `404`. A run still going (and not stale) is `409`, and so is an application with no failed or stale run to re-run (complete, or never run), so repeating the call is safe. The run is started by al-ai's committee listener, so a service running without `AUTO_START_COMMITTEE=true` answers `503`.

`GET /core/applications/{id}/audit-pack` returns the stored audit record plus its hash, and, so the PDF, the CSV and the on-chain hash all come from one response, the documents behind the decision and a check that they agree (the other keys are listed after the example). The `record` keeps the exact keys it is stored and hashed with (camelCase), so hash it as it is and compare the result with `audit_hash`:

```json
{
  "application_id": "app-funded",
  "audit_hash": "3b7c...",
  "record": {
    "aiCalls": [ { "id": "call-1", "sha256": "e4d9..." } ],
    "applicationId": "app-funded",
    "creditMemo": "Strong affordability ...",
    "decision": "approved",
    "loanType": "mortgage",
    "principalCents": 29000000,
    "riskTier": "A",
    "signedOffAt": "2026-09-18T11:00:00Z",
    "termMonths": 360,
    "underwriterId": "underwriter1"
  }
}
```

The example shows only the record's part. The response also has `application` (the summary, with the `decision` and its `reason`, and the `loan_note` with the mint's `tx_hash`), `audit_tx_hash`, `valuation`, `affordability` and `policy_gate` (the stored maps, `null` if there is no review document), `agent_calls` (each call the record lists: agent, provider, model, output, time, the hash the record gives it and whether the stored call still hashes to it) and `verification` (the record's hash worked out again, the stored hash, the loan note's, the registry's when the server has a chain, and `verified`, true only when every hash that could be checked agrees). A borrower gets 403, another broker's application 404, and an application with no loan note yet 409.

## 9. Application status

![Status transitions](diagrams/08-status-transitions.png)

*Figure 4. Application status.*

| From | To | Triggered by |
|---|---|---|
| `Draft` | `Applied` | Borrower submits |
| `Applied` | `AI Deliberated` | The AI review finishes; a failed run keeps the status at `Applied` |
| `AI Deliberated` | `Underwriter Approved` or `Declined` | Underwriter decision |
| `Underwriter Approved` | `Funded` | The loan note is minted |
| `Funded` or `Declined` | `Closed` | Underwriter closes it |

No other status changes are valid. Firestore stores each status as exactly the string shown (`Draft`, `Applied`, `AI Deliberated`, `Underwriter Approved`, `Declined`, `Funded`, `Closed`), because al-ai matches on it. `aiRunStatus` separately records whether the AI run is `running`, `failed` or `complete`.

## 10. Key flows

![Affordability and valuation](diagrams/02-flow-affordability-valuation.png)

*Figure 5. Checking affordability and a property.*

![Submit and AI review](diagrams/03-flow-submit-ai-review.png)

*Figure 6. Submit and AI review.*

![Sign-off and mint](diagrams/04-flow-signoff-mint.png)

*Figure 7. Sign-off and mint. These are two separate calls.*

## 11. Terms

| Term | Meaning |
|---|---|
| ID token | Firebase's signed token for a user. It contains the user id and role |
| Admin SDK | A server library that accesses Firebase with a private key, outside the client rules |
| LTV | Loan to value: the loan amount divided by the property value |
| DTI | Debt to income: monthly debts and repayments divided by monthly income |
| HELOC | Home equity line of credit: borrowing secured against a home the borrower owns |
| WAF | Web application firewall: checks and limits requests before they reach the APIs |
