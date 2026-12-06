# Tutomax Sprint 2: Test Results

Run date: Sat 5 Dec 2026 (final runs after the Day 8 work, including the last code change, the roster rule for deactivated students).
Environment: Windows 11, Python 3.13, Node 24, SQLite temporary databases, Vitest with jsdom, headless Chromium for the browser runs. The laptop had little free memory, so the backend suite was run in three batches of test files. Raw output is in the folder `test-results-raw`.

## 1. Summary

| Suite | Tool | Executed | Passed | Failed |
|---|---|---|---|---|
| Backend (API, models, migrations, flows) | pytest, 61 test files in 3 batches | 1061 | 1061 | 0 |
| Frontend (pages, accessibility, components) | Vitest + Testing Library + axe, 23 files | 343 | 343 | 0 |
| End-to-end demo path from an empty database | Playwright suite, laptop, tablet, mobile | 3 | 3 | 0 |
| Wireframe conformance, 3 viewport sizes | Playwright, no sideways scroll, tap targets, axe WCAG A and AA | 204 page states | 204 | 0 |
| **Total automated checks (first three rows)** | | **1407** | **1407** | **0** |

Also clean: TypeScript type check (`npx tsc -b`) and the production build (`npm run build`).

Backend batches: files 1 to 21 gave 337 passed, files 22 to 41 gave 293 passed, files 42 to 61 gave 431 passed (total 1061).

One honest note. In one full frontend run a single sign-up test (`src/test/signup.test.tsx`, "shows the wrong-code message...") timed out at the default 5 seconds while the laptop was busy. It passed when run alone (57 of 57) and the full suite then passed 343 of 343. Frontend tests can time out when other programs use the machine. The result of the final run is the one reported above.

## 2. What the tests cover (Sprint 2)

| Area | Examples |
|---|---|
| Tutor sign-up with academy code (CR-01) | code format and uniqueness, wrong-code message, valid-code message, academy name hidden before approval, LinkedIn format check, OTP, pending state, 403 `account_pending`, sign-up rate limit |
| Approval | join request list, approve, reject, regenerate code, old code refused |
| Platform Admin | setup command, onboard an academy, users across academies, system health |
| Invitations | invite, list, resend, class link for a student, parent-to-child link, links in all 10 email templates match real pages |
| Classes and enrollment | classes, tutor subjects, weekly schedule, enroll, transfer inside an academy, leave, student detail, filters |
| Fees, invoices, payments | fee structures, invoice generation without duplicates, transfer rule, replaced-fee rule, tax, reminder, test cards on the fake gateway, signed webhook (forged, old, repeated, wrong amount), double-start race |
| Grades | terms, tutor grade entry with the 0 to 100 check, admin history, student view |
| Reports | attendance and revenue reports, CSV export with correct Urdu and accented names |
| Notifications and email | absence alert, fee reminder, report-ready, retry, alerts inbox, email outbox preview, Brevo adapter against a mock |
| Hardening | persistent login lockout, 30-guess burst (5 refused, 25 turned away), per-IP limits that survive a restart, forgot-password timing, academy time zone, audit trail append-only, production start-up guard |
| Database | migrations 0001 to 0011, one head, `alembic check` clean, every migration up and down produces valid PostgreSQL SQL |
| Quality | accessibility (axe) on 201 and 204 page states, keyboard walk of 12 pages, installable app (PWA) check |

The full list of test cases with steps and expected results is in `Test_Cases_and_Scripts`, and the file-by-file counts are in `Test_Inventory.csv` and `Test_Inventory_by_area.csv`.

## 3. Second-person runs (Definition of Done)

A story counts as Done only when somebody other than the author ran it and wrote down what they did. Those runs are in each person's Sprint 2 worklog (`sprint/sprint2/worklogs/`) and in the Product Owner acceptance records (`sprint/sprint2/reports/po-acceptance-1.md` to `po-acceptance-5.md`). The larger ones from the last two days:

| Run | By | Result |
|---|---|---|
| Fee, invoice and payment APIs with real rows (S2-14, S2-15) | Abdul Rehman Javaid | 61 of 61 and 82 of 82 checks |
| Payment pages 48 to 51 | Javeria | 36 of 36 |
| Fee pages 22 to 25 in a browser at 360 px | Maneeha | found one defect (screen 25), fixed, re-run |
| Login lockout burst (S2-23) | Javeria | found 19 of 30 simultaneous guesses checked; fixed; re-run gives 5 refused and 25 turned away |
| Reports API (S2-12) | Qurat ul Ain | 57 of 57; found the CSV encoding problem, fixed |
| Student dashboard and report pages | Maneeha | 106 of 106 |
| Grades, student detail and leave (S2-18, S2-09) | Abdul Rehman Javaid | 54 API checks and a browser run at three widths; found "NaN" date, fixed |
| Parent dashboard and PWA (S2-17, S2-13) | Abdul Rehman Javaid, Qurat ul Ain | 28 of 30 (two script errors), PWA installability 3 of 3 |
| Audit trail, platform users and health, `dev.cmd -Empty` | Javeria | pass, 2 misses were her own script |
| Emails and Notifications page, every email link opened | Maneeha | 4 of 4, 6 of 6, 8 of 8 per size |
| Playwright demo path | Qurat ul Ain | went from 0 of 3 to 3 of 3 after two timing-dependent lines were fixed |

## 4. What was not tested, and why

| Not tested | Why | What it means for the demo |
|---|---|---|
| Real email delivery through Brevo | No Brevo account, API key or verified sender exists yet | Emails are written to the outbox and shown in the Email preview tab. The Brevo adapter and failure handling are tested against a mock. Steps to switch on real email are in `docs/email-delivery.md` |
| PostgreSQL | No PostgreSQL server on the development machine | All tests run on SQLite. Every migration produces valid PostgreSQL SQL (checked offline), but no real server has accepted it |
| Real card payments | No Paddle sandbox keys | Payments use the built-in fake gateway with test cards |
| A real phone | No device available for the project | Mobile layout was checked at 360 px in a browser, with a tap-target and accessibility check |
| Lighthouse score | Not installed | The PWA was checked with the browser's own installability test |
| Docker image and Render deployment | Docker is not installed and nothing is deployed | Files are written and read, not built or hosted |
| Screen reader | None available | Automated axe checks and a keyboard walk only |

## 5. Known open items found by testing

- The audit trail refuses SQL UPDATE and DELETE, but dropping the whole table is not blocked at database level.
- The "no live code" miss counter is kept in memory, so after a restart an unknown address gets five fresh guesses.
- Deactivated students: the Product Owner decided on the last day that they leave the attendance sheet unless a mark for that session is already saved (built, with a test).
- Concurrency behaviour on PostgreSQL (advisory locks in the lockout code) has never run there.
