# Sprint 2 integration notes (Javeria, written Day 7)

Status of this file: a PLAN, not a design review. Nothing here is accepted by the Product Owner yet; Sprint 2 planning
decides scope. The only code behind it is the Brevo adapter (section 1), which has run against mocked HTTP only.

SRS anchors: FR-4.4 to 4.6 (test-mode payment), FR-6.1 to 6.5 (notifications, more than one channel, delivery status
visible to the Academy Admin), NFR-12 (payment and notification logic separated from the rest), data model entity
`Notification(id, user_id, event_type, channel, status, sent_at)` and `Payment(id, invoice_id, gateway_reference,
status, attempted_at)`.

## 1. Brevo email adapter

### What exists (Day 7)
- `app/backend/app/email/brevo.py`: `BrevoEmailBackend(api_key, sender, client=None, timeout=10)`. POST
  `https://api.brevo.com/v3/smtp/email`, header `api-key`, JSON `sender`, `to`, `subject`, `textContent`
  (`htmlContent` only when present). Success is HTTP 201 and the returned reference is `messageId`.
- Errors: missing key fails before any request (`EmailError` naming `BREVO_API_KEY`); any non-201, a network error
  or a 201 without `messageId` becomes `EmailError`. Messages carry the status code or exception type only, never
  the key, the recipient's code or the response body.
- Config: `EMAIL_BACKEND=console` (default, unchanged), `EMAIL_BACKEND=brevo`, `BREVO_API_KEY`, `BREVO_SENDER`
  (optional, default is a placeholder address).
- Tests: `tests/test_email_brevo.py`, 18 passing, `httpx.MockTransport` through the `client=` seam. They were the
  strict xfail spec from Day 6; the markers are removed.

### Not done, and what is NOT proven
- Never called against the real Brevo API. Real requirements we do not know yet: a verified sender or domain
  (Brevo rejects unverified senders), account IP restrictions, free-plan daily limit (check current number in the
  Brevo dashboard before relying on it), exact error JSON. Treat the adapter as "matches the documentation".
- No retry or backoff. A failed send raises `EmailError` to the caller. Today invite/OTP/reset call
  `mailer.send(...)` inline, so a Brevo outage makes the request fail after the invite or code was stored. For OTP and
  reset this is recoverable (Resend), for the invite the user exists but the email is lost (Abdul Rehman Javaid's Day 6 note). Fix in
  Sprint 2: either catch `EmailError` at the call site and report "we could not send the email, try again", or
  (better) the outbox pattern in section 3.
- `httpx.Client` is synchronous and blocks the request thread for up to the timeout (10 s). Acceptable for the
  course demo; move to a background task when the notification module exists.
- HTML templates: only plain text exists (`email/templates.py`). Brevo can also use its own template ids; we do not.
- Webhooks (delivered, bounced, blocked) are not handled. FR-6.5 needs delivery status, see section 3.

### Next steps (small, in order)
1. Create a Brevo free account, verify one sender address, store the key in `.env` only (never committed).
2. One manual send to a real inbox with `EMAIL_BACKEND=brevo`; record the real response in the worklog.
3. Decide the failure policy at the three call sites.
4. Add a Brevo-specific smoke test marked `skip` unless `BREVO_API_KEY` is set (never runs in CI by default).

## 2. Payment gateway, test mode (FR-4.4 to FR-4.6)

Not started, and no code exists. Plan only.

- Gateway choice is open. Candidates with a sandbox: Stripe test mode (best docs, card number `4242...`), PayPal
  sandbox. Local gateways (JazzCash, Easypaisa) have sandboxes too but need merchant onboarding; do not assume they
  are quick. Decision needed from the PO at Sprint 2 planning. Check each provider's current sandbox terms before
  committing; the above is from memory.
- Separation (NFR-12): a `payments` package with a `PaymentGateway` interface (`create_checkout(invoice) ->
  {gateway_reference, redirect_url}`, `parse_webhook(headers, body) -> PaymentEvent`), a `FakeGateway` (default in dev
  and tests, always available offline, can be told to succeed or fail) and one real test-mode adapter. Same shape as
  `EmailBackend`, selected by `PAYMENT_BACKEND`.
- Flow: invoice unpaid -> user presses Pay -> API creates a `Payment` row (`pending`, `gateway_reference`) and returns
  the redirect -> gateway calls our webhook -> we verify the signature, find the Payment by `gateway_reference`, set
  `successful` or `failed`, update the invoice in the SAME transaction. The browser redirect back is only a display;
  never mark paid from the redirect (it can be forged).
- Idempotency: the webhook can arrive twice or out of order. A Payment already `successful` ignores later events;
  unique index on `gateway_reference`.
- Retry path (FR-4.6): a failed Payment stays as history (NFR-10), the invoice stays unpaid, Pay creates a NEW
  Payment row. Overdue is derived from `due_date`, not stored by the gateway code.
- Test plan: FakeGateway success, failure then retry success, duplicate webhook, bad signature (401, nothing
  changes), webhook for an unknown reference (404/ignored, no 500), paying an already paid invoice, a parent paying
  another family's invoice (FR-5.4: 404).
- Secrets: gateway keys and webhook secret in `.env`, test keys only.

## 3. Notification event model (FR-6.1 to FR-6.5)

Goal: the rest of the app says WHAT happened; one module decides WHO is told, over WHICH channel, and records the
outcome.

```
domain code ---emit(event)---> notifications.dispatch ---> Notification rows (queued)
                                                  \--> worker/loop sends via channel backends
                                                         email: EmailService (console | brevo)
                                                         second channel: SMS or WhatsApp (open question)
```

### Events (event_type)
| event_type | Trigger | Recipient | FR |
|---|---|---|---|
| `attendance.absent` | attendance saved with status absent | parents of that student | 6.1 |
| `fee.reminder` | invoice due in N days, or overdue | payer (parent or student) | 6.2 |
| `payment.succeeded` / `payment.failed` | gateway webhook | payer | 4.5, 4.6 |
| `report.available` | a report is published | parent, student | 6.3 |
| `auth.invite`, `auth.otp`, `auth.password_reset` | Sprint 1 flows | the user | (existing) |

The three `auth.*` mails stay on the direct `EmailService.send` path in Sprint 2 (time critical, the user is waiting,
and they work). Only migrate them if there is spare time; do not touch them for the sake of tidiness.

### Table (matches the SRS entity)
`notifications(id, user_id, academy_id, event_type, channel, status, sent_at, created_at, provider_ref, error,
attempts, dedupe_key)`
- `status`: `queued`, `sent`, `failed` (later `delivered`, `bounced` from webhooks).
- SRS lists `id, user_id, event_type, channel, status, sent_at`; the extra columns are our proposal and need Abdul Rehman Javaid's
  review of the data model. `academy_id` is for NFR-9 and for "visible to the Academy Admin" (FR-6.5).
- `dedupe_key` (for example `attendance.absent:<session>:<student>`) with a unique index so a corrected attendance
  mark does not alert the parent twice. This matters: attendance can be corrected (S1-17 history).
- Never store the message body or an OTP in this table. `error` holds a short code, not the provider's response.

### Rules to decide with the PO
- Parent preferences or opt-out? SRS does not say; default is "no opt-out" for Sprint 2.
- Absent alert timing: immediately on submit, or batched at the end of the day? Immediate is simpler.
- Second channel (FR-6.4): SMS gateways cost money; WhatsApp Business needs approval. The cheapest believable option
  for the course may be an in-app notification ("Notifications" screen exists in the portal list of the SRS) plus
  email. Needs PO confirmation that in-app counts as a "messaging channel".

### Sending
Phase A (simple): `dispatch` inserts rows and sends inline in a FastAPI `BackgroundTasks` job after the commit, so
a Brevo outage never fails an attendance save. Phase B (only if needed): a polling loop that retries `failed` rows up
to 3 times. In-memory counters and background tasks are per process, as with our rate limits; fine for SQLite dev.

## 4. How the Brevo spec tests are used
- Run: `python -m pytest tests/test_email_brevo.py -q` from `app/backend` (about a second, no network).
- They are the contract for any future email backend: copy the structure for a new provider.
- Any change to `brevo.py` must keep "the error never contains the key, the OTP or the response body" tests green.
- The notification module should be tested the same way: inject a fake `EmailBackend`, assert on rows and calls, never
  on the network.

## 5. Open questions for Sprint 2 planning
1. Which gateway, and who creates the sandbox account?
2. Is in-app notification enough for FR-6.4's second channel?
3. Failure policy for invite emails (section 1)?
4. Who owns the notifications table (Abdul Rehman Javaid for the model, Javeria for the module)?
