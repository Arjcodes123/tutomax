## Javeria, Day 6 (Thu 3 Dec 2026)
**Done:**
- **State file:** S2-14 Done (Abdul Rehman Javaid's run, 61 of 61, plus the PO's acceptance), S2-07, S2-08 and S2-01 Done (accepted in `reports/po-acceptance-1.md`).
- **S2-19, the PO's reduced scope (absence alert and fee reminder by email):** new `app/backend/app/notifications/` (`delivery.py`, `send.py`), table `notifications` (`app/models/notifications.py`, migration **0006**), command `python -m app.notifications.send [--date] [--academy]`. Absence alert for a current `absent` mark of the last 7 days; one reminder when an invoice is due within 3 days and one when it is overdue; to the student and linked parents; each once per person; the status (`sent` or `failed`) is stored. The admin's "Resend Reminder" is now recorded too (`app/billing/service.py`). Contract section 18. The 3 and 7 day numbers are my choice, the PO has not confirmed them.
- **S2-23, forgot-password timing:** the account lookup and the email now happen after the 202 has gone out (`app/password_reset/`); a failure there is only logged.
- **S2-15, two bugs of mine fixed (`app/payments/service.py`, contract 16):** (1) a parent pressing Pay while the student had an open attempt (or the other way round) got the other person's attempt, and charging it answered 404. Found reading my code, reproduced with a test before the fix. (2) Maneeha's finding: two starts at the same moment made two attempts. Reproduced live (7 of 8 double starts). Fixed with a unique index on open attempts (`app/models/payments.py`, migration **0007**, which first closes any older doubles). Also: the fake card form now answers 409 `invoice_paid` when another attempt paid the invoice meanwhile.
- **Second-person run of Maneeha's payment pages (screens 48 to 51):** below.

**Tests/verification (real runs):**
- New `tests/test_notifications.py` (20 collected), 2 new tests in `test_password_reset.py`, 2 in `test_payments.py`.
- 14 related test files (notifications, billing, payments, password reset, email, invitation links, sign-up, e2e, session revocation, migrations, devdb): **298 passed**. That run was before the double-start fix; after it `test_payments`, `test_migrations`, `test_devdb`: **49 passed**; `test_reports`, `test_admin_dashboard`, `test_notifications`: **38 passed**. **I did not run the whole backend suite.**
- Frontend: `npx vitest run src/student` **22 passed**, `npx tsc -b` clean. I changed no frontend file and did not run the whole frontend suite or the build.
- Alembic on a scratch file: upgrade to 0007, `alembic check` "No new upgrade operations detected", one head, downgrade to base, upgrade again.
- **Live, S2-19 and forgot password (my own work, not a second-person run):** fresh database from migrations (0001 to 0006 then), seed, own outbox, uvicorn 8497, script `jav6/live.py`: **35 of 35**. A tutor submits an absence through the API (no mail from the submit); the command sends 2 alerts (student, linked parent), a second run none; fee and real generation; 14 days before due nothing, 3 days before 8 reminders; the parent pays one with a test card; the overdue run sends 6 and skips the paid one; admin button recorded; with Brevo chosen and no key (fails before any network call) 2 `failed`, exit 2, no address in the output, no resend by the next good run. Forgot password, 10 known and 10 unknown addresses: median 9.0 ms and 7.3 ms, all known ones got their link. A small sample on one laptop, not a proof of equal timing. The first run stopped on my script's wrong OTP address.

**Second-person run of Maneeha's payment pages** (headless Chromium, 360 px, fresh database from migrations, seed, API 8498, Vite 5498, outside hosts blocked; script `jav6/pages.py`, my checks on her browser helper). First run **35 of 36** (the double start, in my server code); after the fix, whole run again **36 of 36**.
| Case | Result |
|---|---|
| 48 student list | Amount owed equals the database; four invoices, one overdue |
| 49, 51, 50 overdue invoice | Opening creates nothing; declined card shows the reason, invoice unpaid; Try Again, 4242 pays; reload shows the same, no new attempt; detail lists both attempts |
| Pending attempt and a signed wrong amount | "Payment Not Finished"; after Check again the mismatch text, invoice unpaid |
| Parent pays while the student's card form is filled | Parent pays; the student's press says already paid, one success only |
| Linked parent | Sees the child's name and invoices, declined then paid, payer is the parent; another payer's result page and another student's invoice are not found |
| Gateway set to `paddle` | "Online payment is not available right now.", button usable, no attempt |
| Suspended academy | Refused |
| Script errors, server tracebacks | None; servers stopped, ports free |
No defect found in her pages. Not run: real phone, screen reader, keyboard walk (she did one), a real gateway.

**Problems hit:** the targeted test run was slow with a browser run beside it. Teammates were editing the tree while I tested (grade API, report pages, fee pages).
**Not done / limits (said plainly):**
- **S2-19 is In Review (1 left), not Done:** nobody but me has run it. Not delivered at all: second channel, retry (so NFR-6 is not met), admin view of the status, report-ready notice, screens 32, 52, 53. No real email was ever sent. No scheduler: if nobody runs the command, nothing goes out. A `failed` message is lost unless the admin presses the button (fees only). A mark corrected after the alert sends no correction. The PO's acceptance pass was written before this existed and says "no attendance alert".
- **S2-15 is In Review (1 left):** the PO rejected it as a whole and wrote that the payment pages will not be built; they now exist and I ran them. Her decision. My two server fixes and migration 0007 have no second-person run. FakeGateway only. A student and a parent paying in the same instant can still both succeed (recorded, refund by hand). PostgreSQL never run, including the new partial index.
- **S2-23 In Progress (1 left):** only the forgot-password timing. The per-IP and code-screen counters are still in memory. Resend of a code still answers later for a known address when the provider is slow (not measured).
- **S2-20 Blocked:** no Brevo account or verified sender; I read no `.env` and used no key.
- S2-26 (1) not started. README: its "Sprint 2 so far" and section 5 still say join requests and the invitation screen are not built, and section 8 still lists the old timing gap. I did not edit it.
- My share: 23 points left after Day 5, **6 after today** (S2-15 1, S2-19 1, S2-20 2, S2-23 1, S2-26 1). Part of that drop is the PO's reduction of S2-19, and 2 points (S2-19, S2-15) still need a second person. S2-20 will not move without the owner.
**Blocked on:** S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner).
**Asks (for teammates):**
- Abdul Rehman Javaid: (1) second-person run of S2-19 (contract 18) and of the two payment fixes with 0007, ideally inside the fresh-database run. (2) I added `models/notifications.py` and an index in `models/payments.py`; head is now **0007**. Dev databases need `.\dev.cmd -Reset` once. (3) Launch checklist: head 0007, and schedule `python -m app.notifications.send` (hourly is enough) beside generation; its "no history" line about the reminder is outdated.
- Qurat ul Ain: (1) accept or change: due soon = 3 days, absence alerts go back 7 days, parents are mailed too, a failed message is never resent. (2) Alerts go by command; if you want them at the moment of the submit it needs a call in your `teacher_api.py`, and the tutor would then wait for the mail provider unless it runs after the answer. (3) Keep or drop the payment pages. (4) User Manual: fees need a line on the automatic reminders.
- Maneeha: your two-attempts finding is fixed and rerun; your pages need no change for it (the second request now gets 200 with the same attempt).
**Plan for tomorrow (Day 7):** my part of the fresh-database run (invitations, join requests, generation, notifications, payment), fix what the second-person runs find, S2-26 paragraph.
**Hours:** worked about 4 of 4 planned
