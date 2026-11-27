## Javeria, Day 7 (Wed 11 Nov 2026)
**Done:**
- State file `sprint/state/javeria.json`: S1-05, S1-06, S1-07, S1-16 set to Done. Reason: Abdul Rehman Javaid wrote in his Day 6 worklog "approve, Done" for S1-05, S1-06, S1-07 and "approve, Done from my side" for S1-16 after a real run (port 8065) and reading my tests. DoD is met (code run, tests pass, review by a teammate). S1-08 was already Done.
- Re-probe of Qurat ul Ain's attendance fixes (her ask). Throwaway test file in `tests/`, deleted afterwards, nothing left in the repo. Results on the real routes with seeded data, a session moved really into the future:
  - Demo mode OFF: `?today=2100-01-01` on the attendance PUT gives 409 `session_in_future`; nothing is written to `attendance` or `attendance_history`; dashboard answers with the server date, not the asked one. Also tried a repeated `today` parameter, `today=2026-11-04&today=2100-01-01`, and an `X-Demo-Mode: 1` header: all ignored. `today=garbage`, empty and `2026-02-30` give 422, no 500.
  - The switch is strict: only the exact value `1` turns it on. `0`, empty, `true`, `yes`, `01`, ` 1` and `1 ` all count as off (409). That is safe but could surprise someone who writes `TUTOMAX_DEMO_MODE=true`; worth one line in the README (Abdul Rehman Javaid's file, I only ask).
  - `student_id`: `"1"`, `1.0`, `true`, `null`, `1.5` all give 422 `validation_error`. Good, `StrictInt` bites.
  - `changed_at` in the history endpoint ends in `Z` (sample `2026-11-15T15:54:31Z`) and there is no `+00:00` anywhere in the PUT answer.
  - Finding 1 and 2: confirmed fixed. Not retested: a PUT with demo mode on in a real uvicorn (the unit tests run with it on).
- Brevo adapter seam (SPIKE, see honest status): `app/backend/app/email/brevo.py` now sends through `httpx` as my Day 6 tests described. `client=` argument is the test seam. Missing key fails before any request; non-201, network error and 201 without `messageId` raise `EmailError` with only the status code or exception type. `app/backend/app/email/service.py`: `BREVO_SENDER` env var is read when `EMAIL_BACKEND=brevo`. Default is still `console`; the invite, OTP and reset code is not changed.
- `app/backend/tests/test_email_brevo.py`: the strict xfail markers are removed (they pass now), the stub test is replaced by "building the backend does no HTTP", and 6 new tests: 201 without `messageId`, 201 with non-JSON, 200 instead of 201, sender from env, default backend still console. 18 tests in the file.
- `docs/sprint2-integration-notes.md`: Brevo plan, payment gateway test mode plan, notification event model (events, table, dedupe key, rules to decide with the PO), how to use the Brevo spec tests, open questions.

**Honest status (spike vs finished):**
- Finished: the S1 stories above, the re-probe, the xfail to pass conversion in the mocked tests.
- Spike / unproven: the Brevo adapter has NEVER talked to the real Brevo API. No account, no key, no verified sender. It matches the documentation as I remember it plus my own mocks, so a mock that is wrong would make a wrong adapter pass. There is no retry, the call is synchronous with a 10 s timeout, and the three Sprint 1 call sites still do not handle `EmailError` on a Brevo outage. This is not a Sprint 1 deliverable and is not in the burndown.
- The payment and notification parts of the notes are plans only. No code. The gateway sandbox details are from memory and must be checked before Sprint 2 planning.

**Tests/verification:** full backend suite `python -m pytest -q` in `app/backend`: 204 passed, 0 failed, 0 xfailed (was 188 passed + 11 xfailed = 199 tests; the Brevo file gained 5 net: 6 new, 1 stub test removed). Brevo file alone: 18 passed in about 4 s. Probe: 43 throwaway tests passed (first run had one error of my own in `test_z`, fixed and rerun). Not run: frontend (not my area, not touched), a real uvicorn (the adapter is not used by any route unless `EMAIL_BACKEND=brevo`).
**Problems hit:** my first probe file imported the `_all` helper wrongly (`import *` skips underscore names), my mistake, fixed. Probe runs are slow (about 50 s for 40 tests with argon2).
**Blocked on:** None.
**Asks (for teammates):**
- Abdul Rehman Javaid (50% today, low priority): read section 3 of `docs/sprint2-integration-notes.md`; the `notifications` table fields are a proposal for you to own. Also, a README line that `TUTOMAX_DEMO_MODE` must be exactly `1`.
- Qurat ul Ain: Sprint 2 planning questions at the end of the notes file (gateway choice, is in-app notification enough for FR-6.4). No answer needed before Day 10.
- Maneeha: nothing today.
**Plan for tomorrow:** Day 8: peer-review whatever lands (Maneeha's S1-11 fix after Abdul Rehman Javaid's 429 finding if it is in; Qurat ul Ain's attendance UI against screens 35 to 37 in a real browser on my own ports), another second-person run of `dev.cmd` with all four flows in the browser. Nothing new in scope.
**Hours:** worked 4 of 4 planned
