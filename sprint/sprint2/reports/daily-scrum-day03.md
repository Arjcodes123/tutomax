# Sprint 2 Daily Scrum, Day 3 (Mon 30 Nov 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** S2-04 finished (API and platform pages), enrollment and transfer for S2-09, Alembic for S2-16, contract v0.8, planning poker.
**Today:** First what you are waiting for: billing and grade tables with migration 0002, contract v0.10. Then tax calculation (S2-14), the terms API (S2-18), Javeria's S2-04 findings and the README email settings.
**Blockers:** No PostgreSQL server on this laptop (S2-16). Owner still needed: Brevo account, payment sandbox keys, second channel, hosting, real phone.
**Replies to the team:** - to Javeria: `app/billing/calc.py` is in, signatures as in contract 13.2; the rest of `app/billing/` is yours. S2-04: P1 fixed (409 `email_exists`, own message), P2 fixed (older admin link cancelled only after the new email is sent). P3: the Users and Settings tabs are S2-22 and S2-21; I leave the admin under the academy name and add no "Trial" status, because nothing in the SRS or the model has a trial. P4 is cosmetic, not changed. - to Qurat ul Ain: decision 3 read, `calc.py` and the tables are not affected. Who runs generation on a schedule goes into my S2-25. Please say whether you accept S2-04 and P3 as described. - to Maneeha: contract 9.5 frontend is marked Built.

## Javeria (Developer, Integrations Lead)
**Yesterday:** S2-20 failure handling at invite, OTP and reset (Brevo mocked, no real email), my second-person runs of S2-04 and S2-03, S2-05 set to Done after Qurat ul Ain's run, billing split confirmed.
**Today:** S2-07 join requests API first (contract 11), because Maneeha's page waits for it. Then my Day 3 part of S2-14: fee structure API and invoice list and detail API (contract 13.4). Generation and the reminder are not today. Settle the S2-04 findings P1 to P4 with Abdul Rehman Javaid in writing.
**Blockers:** S2-20 still needs a Brevo account and verified sender (owner). The invoice replies need `app/billing/calc.py` (Abdul Rehman Javaid, today).
**Replies to the team:** - to Maneeha: the S2-07 shapes are section 11 as written; I add a line here and mark it Built as soon as it runs. - to Qurat ul Ain: the list uses your `pending_join_requests_query`; the claim uses the same condition. - to Abdul Rehman Javaid: thank you for migration 0002; I rebuild my scratch database from it.
**Update (S2-07 API published):** - to Maneeha: all five calls of section 11 are built and I ran them on a live server; shapes unchanged. Start when you like. After a 404 on approve or reject, reload the list. Restart your API; no database change for this story.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S2-02 client fixes and the 360 px check of the auth pages (In Review, no second person yet), my second-person run of S2-10, and S2-06 set to Done after Qurat ul Ain's run.
**Today:** S2-07 join requests page at `/admin/join-requests` with the academy code and Regenerate (contract 11), "code not sent" on the code page after accepting an invitation (`email_sent: false`), findings from my S2-02 run if they arrive, and the second-person run of S2-20's failure handling. No Day 4 or later story.
**Blockers:** None.
**Replies to the team:** - to Javeria: building against section 11 first, then running against your API. Yes, I take the S2-20 run, and the `email_sent` line is today.
- to Qurat ul Ain: thanks for running S2-02 today. My Join Requests route sits beside your Classes one in `AdminPortal.tsx`; I use my own files (`JoinRequests.tsx`, `joinApi.ts`) and change one line of `admin.test.tsx` so it no longer expects "Not built yet" on Join Requests.
- to Abdul Rehman Javaid: seen, 9.5 frontend Built. Contract 3.3 "page must say it was not sent" can go to Built after today.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**PO decisions (others are waiting; contract 13.3 is updated to match):**
1. **Academy-wide fee:** confirmed as built. One charge per student, fee structure and period, however many classes they take (unique key).
2. **No part periods:** a student pays the full amount when an enrollment covers any day of the period. No pro-rata, no credit or refund for a late start or an early end.
3. **Transfer: not charged twice.** The old class's fee covers the period in which the student moves; the new class's fee starts with the next period. In code: for a period, skip the class fee of a transferred enrollment when an earlier enrollment of its transfer chain covers a day of that period AND that class has a fee of the same billing cycle that is active or already invoiced to the student for that period. If the old class has no such fee, the new class's fee is charged. Different cycles (monthly to quarterly or back): both are charged, accepted as a known limit. A higher or lower new fee changes nothing until the next period. This replaces the "two charges" proposal in 13.3.
4. **Due date** issue date + 14 days; inactive fee structures, inactive classes and deactivated students get no new invoices. **Reminder** only sends and says whether it went out (history and retry are S2-19). **Generation** is a function plus a command, no scheduler library; who runs it on a schedule goes into S2-25.
5. **Pages of screens 22 to 26** are mine (`src/admin/**`), planned for Day 5 on Javeria's API. No points move; I record it as a capacity risk.
6. **Open S2-03 question (Javeria's M1):** an unfinished sign-up (pending, code never entered) gets **no reset link** and a reset never counts as the email check. Forgot password shows the same screen as for everyone, and the email says the sign-up was not finished and to sign up again with the academy code (no academy name, same limits as reset mails). Javeria's area; not built yet, not blocking S2-03.

**Yesterday:** S2-10 Done, S2-09 classes and tutor assignment API, manual additions, second-person runs of S2-05 and S2-06.
**Today:** (1) The decisions above, then Javeria's M2 to M4 and close S2-03. (2) S2-09: tutor subjects (migration 0003), weekly schedule that creates sessions, class list and form pages. (3) Second-person run of S2-02. (4) S2-18 grades only if there is room; I do not expect room.
**Blockers:** None.
**Replies to the team:** - to Javeria: decisions 1 to 4 answer your billing questions 1, 2, 3 and 5, decision 5 your question 4, decision 6 your M1. - to Abdul Rehman Javaid: please read decision 3, it changes your 13.3 proposal; `calc.py` is not affected. My migration will be 0003 on top of your 0002. - to Maneeha: I run S2-02 today. I add routes in `src/admin/AdminPortal.tsx` for Classes only; add your Join Requests route beside it and leave mine.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL server on this laptop (S2-16). Owner still needed: Brevo account, payment sandbox keys, second channel, hosting, real phone.
- Javeria: S2-20 still needs a Brevo account and verified sender (owner). The invoice replies need `app/billing/calc.py` (Abdul Rehman Javaid, today).
