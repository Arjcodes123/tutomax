# Sprint 2 Planning (Thu 26 Nov 2026)

Scribe's record, compiled from each member's Day 1 planning notes (`sprint/sprint2/standups/day01/`).

## Attendees
Abdul Rehman Javaid (Scrum Master), Javeria, Maneeha, Qurat ul Ain (Product Owner).

## Inputs
- Lecturer's feedback: a teacher sign-up form was expected, and every teacher must give a LinkedIn profile.
- Change Request CR-01 and SRS v1.1.
- Team rule: **everything left in the product backlog is Sprint 2.**

## Sprint goal
Finish the product described in SRS v1.1: a new academy can be set up with no seed data, tutors join by sign-up or
invitation, the admin runs classes and fees, students and parents see their data and pay in test mode, and
notifications, reports, the audit trail and deployment are in place.

## Scope and capacity
26 stories, 179 points, 8 working days (Thu 26 Nov to Sat 5 Dec). That is 22.4 points a day against 9.8 in Sprint 1,
about 2.3 times. All four members raised this as their main concern. Agreed handling:
1. Work in the order S2-03 to S2-10, then payments, grades, dashboards and reports, then the rest.
2. Nothing is marked Done without a second person's written run.
3. The burndown is reviewed honestly at the Day 4 check-in. Nothing is removed from the sprint before then.

## Planning poker: proposed estimate changes (NOT yet agreed; draft points stand)
| Story | Draft (share) | Proposed | By | Reason |
|---|---|---|---|---|
| S2-09 | ARJ 7 | 9 | Abdul Rehman Javaid | Transfer to another academy does not fit "one email, one academy" and needs a design |
| S2-09 | Qurat ul Ain 6 | 8 | Qurat ul Ain | Many screens; transfer needs a design |
| S2-19 | Javeria 8 | 10 | Javeria | Scheduler, retries, delivery status, undecided second channel |
| S2-20 | Javeria 5 | 3 for code | Javeria | Adapter exists; still not Done without a real inbox |
| S2-23 | ARJ 3 | 5 | Abdul Rehman Javaid | Stored lockouts and academy time zone are each real work |
| S2-24 | Maneeha 3 | 5 | Maneeha | Playwright is new to the repository; real phone check |
| S2-26 | Qurat ul Ain 2 | 3 | Qurat ul Ain | Manual, test cases and results |

To settle at the Day 2 scrum.

## Product Owner decisions
- Onboarding an academy asks for the first admin's name and email.
- A new sign-up replaces an unverified one; verified, active and invited accounts are never replaced. Javeria agrees,
  on condition that old codes and reset links die with the replaced sign-up.
- Admin dashboard figures: academy name, active classes, enrolled students, pending join requests.

## Questions for the lecturer (open)
1. Is an installable PWA shell without offline data enough?
2. Which test-mode payment gateway is acceptable, and is a fake gateway enough without sandbox keys?
3. Second notification channel (FR-6.4): does in-app count, or must it be a messaging service?
4. Grades: what score range, and what is a "term"?
5. Transfer to another academy when one email is one account: is a new linked account acceptable?
6. Must the demo be deployed on HTTPS and send real email?
7. LinkedIn: is a format check enough, and may tutors from before CR-01 stay without a profile?

## Needed from outside the code
Brevo account and verified sender, payment sandbox keys, a second message channel, hosting, a real phone.

## Planning poker outcome (settled Fri 27 Nov, Day 2, by the Scrum Master)
Settled in writing before the others' Day 2 work, from each person's own reasons on Day 1. A teammate who disagrees
says so at the next scrum.

| Story | Share | Outcome | Reason |
|---|---|---|---|
| S2-09 | Qurat ul Ain 6 -> 8 | Agreed | Under the Day 2 split she builds classes, subjects, schedule and the screens 12 to 21, including those for enrollment |
| S2-09 | Abdul Rehman Javaid 7, proposed 9 | Not changed | The screens moved to Qurat ul Ain, and the in-academy API fitted the estimate. Cross-academy transfer is only a design until lecturer question 5 is answered; a membership model would be a new estimate |
| S2-19 | Javeria 8 -> 10 | Agreed | Scheduler, retries, delivery status and a second channel are four separate pieces |
| S2-20 | Javeria 5, proposed 3 for code | Not changed | The story includes a real email in a real inbox. 3 points of code may be burnt down; 2 stay until that is shown |
| S2-23 | Abdul Rehman Javaid 3 -> 5 | Agreed | Stored lockouts and an academy time zone are each real work |
| S2-24 | Maneeha 3 -> 5 | Agreed | Playwright is new to the repository, and the phone check is on top |
| S2-26 | Qurat ul Ain 2 -> 3 | Agreed | Manual, test cases and test results |

Computed by script: **179 -> 188 points** (+9). Per person: Abdul Rehman Javaid 56, Javeria 51, Maneeha 43, Qurat ul Ain 38. That is 23.5 points a day against 9.8 in Sprint 1
(2.4 times), so the capacity concern is now bigger, not smaller. The Day 1 burndown figure (163) was recorded
against 179; the 9 added points are a Day 2 scope-estimate change, not lost work.

# Sprint 2 Daily Scrum, Day 1 (Thu 26 Nov 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Since Sprint 1:** CR-01 is approved (tutor sign-up with academy code, LinkedIn profile), SRS is v1.1, and everything left in the product backlog is now this sprint. No work was done on 24 or 25 Nov, so today is Day 1.
**Today:** I go first. Model fields (`join_code`, `status`, `linkedin_url`, plus academy currency and tax rate) with the `account_pending` guard, contract sections for S2-04, 05, 07 and the 08/09 outline, setup command and onboard API for S2-04, and the Swagger dry run for S2-01.
**Blockers:** None for today. Later ones need the owner: Brevo sender, payment sandbox keys, second message channel, hosting, a real phone.
**Planning poker:** S2-01 (1) agree. S2-04 (8) agree, tight because it includes the platform screens and suspend. S2-09 my 7: push back to 9, transfer to another academy does not fit "one email, one academy" and needs a design first. S2-12 my 5 agree. S2-14 my 5 agree if Javeria and I split the billing package on Day 2. S2-16 (8) agree. S2-18 my 3 agree. S2-21 my 5 agree. S2-22 my 3 agree. S2-23 my 3: push to 5 (stored lockouts and academy time zone are each real work). S2-25 (5) agree, but no hosting is chosen yet. S2-26 my 1 agree.
**Concern:** capacity. 179 points in 8 days is 22.4 a day against 9.8 in Sprint 1 (2.3 times). My share is 54 points, 6.75 a day. I do not expect all of it to be Done. We follow the order list (S2-03 to S2-10 first), nothing is marked Done without a second person's run, and we look at the burndown honestly on Day 4. My estimate pushbacks would add 4 points, so they make this worse, not better.
**Replies to the team:** - to everyone: read the contract (v0.7) before building; if a shape does not work for you, tell me and I change the file, please do not drift silently. Your old `tutomax.db` is out of date after my model change: `.\dev.cmd -Reset` once.

## Javeria (Developer, Integrations Lead)
**Since Sprint 1:** CR-01 is approved, SRS is v1.1, the whole backlog is in this sprint, and ARJ's model fields, pending guard and contract v0.7 are in the tree. My Sprint 1 stories are Done. The Swagger dry run I offered on Day 10 I never did; ARJ did one today.
**Today:** S2-05: `redirect_for(user)` in OTP verify first, then `POST /api/signup/tutor` (contract 10) and the LinkedIn profile on invitation acceptance (3.3), with tests and a live run. Then my half of S2-01: the README on a clean copy. S2-07 only if both are really finished.
**Blockers:** None for today. Later: Brevo account and verified sender (S2-20), payment sandbox keys (S2-15), a second message channel (S2-19), all from the owner.
**Planning poker:** S2-01 (1) agree. S2-05 (8) agree, the no-enumeration part is the real work. S2-07 my 3 agree, but reject deletes accounts and needs care. S2-08 my 3 agree only if the parent-child table is there by Day 3. S2-14 my 6 agree provisionally, we split the billing package with ARJ on Day 2. S2-15 (12) agree for the interface and FakeGateway, a real sandbox cannot be Done without keys. S2-19 my 8: push to 10, scheduler, retries, delivery status and an undecided second channel. S2-20 (5): 3 is enough for code because the adapter exists, and it stays not Done without a real inbox. S2-23 my 2 agree. S2-26 my 1 agree.
**Concern:** capacity. 179 points in 8 days is 22.4 a day against 9.8 in Sprint 1, and my 49 is over 6 a day. 25 of mine (S2-15, S2-19, S2-20) partly depend on accounts we do not have. Please ask the owner this week, and count nothing as Done without a second person's run.
**Replies to the team:** - to Abdul Rehman Javaid: yes to all your asks that are today's: `redirect_for(user)`, sign-up per contract 10, `linkedin_url` on accept, a valid Swagger example on the invitation body, and the README run. Open question 5: yes from me, replace an unverified sign-up, on the condition that every old code and reset link dies with it. Reject (S2-07) will delete the OTP and reset rows first.
- to Maneeha: tutor invitation acceptance will refuse a body without `linkedin_url` from today, so the old accept page stops working for tutors until your field is in.
- to Qurat ul Ain: open question 5 matches your decision. I will read your manual sections against my code if the day has room.

## Maneeha (Developer, Frontend Lead)
**Since Sprint 1:** CR-01 is approved and SRS is v1.1: tutors can now sign up with an academy code and wait for approval. The contract is v0.7 and every user object has `status`. My Sprint 1 stories are Done; the parked `client.ts` items from my retro (now S2-02) are not started.
**Today:** S2-06: `/signup`, reuse of the OTP page, `/pending`, the login page link instead of "No self sign-up", LinkedIn profile on Accept invitation for tutors, component and axe tests, `npm test` and `npm run build`. Built against contract 2.7, 3.3 and 10 with mocked replies, because the sign-up API is not in the repo yet.
**Blockers:** None for building. A run against the real sign-up and the LinkedIn check on acceptance needs Javeria's S2-05.
**Planning poker:** S2-06 (5) agree. Two new pages and two changed ones, plus the pending rule on every protected route. Not Done until a second person runs it against the real API. S2-07 my page share (2) agree, if the contract 11 shapes hold. S2-08 my 5: agree for the invite screen and the pending list, but the class and child pickers depend on 12.2 and 12.3, which are still Outline, so I expect risk there. S2-02 (3), the parked `client.ts` items and the 360 px check, agree. S2-11 (3) agree if the API shape is fixed before Day 5. S2-13 (4) agree, install check needs HTTPS or localhost and a real phone is not arranged. S2-17 (5) agree, depends on the parent-child link in S2-08. S2-18 (3), S2-19 (3), S2-21 (2) and S2-22 (2) provisionally agree, their screens have no fixed API yet. S2-24: my 3 push to 5, Playwright is new to the repo and the real phone check is on top. S2-26 (1) agree. My share is 41 points, 43 with that pushback, about 5 a day.
**Concern:** capacity and the waiting chain. 179 points in 8 days is about 2.3 times our Sprint 1 pace, and my pages sit on APIs that are written in the same days. Mocked tests will pass before the real thing is proven, so please count a screen as Done only after a run against the real API.
**Replies to the team:** - Abdul Rehman Javaid: read 2.7, 3.3, 10, 11 and 12.2, the shapes work for me. `status` goes into `User`, a pending user goes to `/pending` from login, OTP verify, every protected route and any 403 `account_pending`, even while OTP verify still returns the old `redirect_to`. Your `src/platform/**` stays yours. Qurat ul Ain: I only add small things to `App.tsx`; please re-read it before you edit.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Since Sprint 1:** CR-01 is approved, SRS is v1.1 and the whole backlog is in this sprint, so my area now includes the admin side. No work was done on 24 or 25 Nov.
**Today:** S2-03 (SRS v1.1 review, acceptance criteria, User Manual sections for sign-up, waiting and join requests) and the S2-10 admin shell (menu and routes in `src/admin/**`, screens 09 and 10). No seed change, nobody needs one.
**Blockers:** None today. Dashboard figures need `GET /api/admin/dashboard`, which is mine for Day 2.
**Planning poker:** S2-03 (3) agree. S2-10 (3) agree, over two days. S2-09 my 6: push to 8, screens 12 to 21 are a lot of UI and transfer needs a design. S2-11 my 5 agree, only if grades (S2-18) exist first. S2-12 my 8 agree, tight with PDF. S2-18 my 5 agree. S2-24 my 3 agree. S2-26 my 2: push to 3, manual, test cases and results are more than 2.
**Concern:** capacity: 179 points in 8 days is 22.4 a day against 9.8, and my 35 (38 with my pushbacks) is 4.4 a day. And acceptance must not pile up on me at the end again, so the reviewer is named today: Maneeha for S2-10, Javeria for S2-03; I run S2-05 and S2-06. On Day 4 we report the burndown as it is.
**PO decisions:** open question 4: yes, onboarding asks the admin's name and email. Open question 5: yes, a new sign-up replaces an unverified one; verified, active and invited accounts never. Dashboard shape 12.1: confirmed (`academy_name, active_classes, enrolled_students, pending_join_requests`), billing keys get added later. Enrolled students = distinct students with an enrollment active today in an active class; pending requests = verified pending tutors.
**Questions for the lecturer (still open):** (1) PWA: is an installable app shell without offline data enough? (2) Which test-mode payment gateway is acceptable, and is a fake gateway behind the interface enough without sandbox keys? (3) Second channel (FR-6.4 says "messaging channel"): does in-app count, or must it be a messaging service? (4) Grades: what score range and what is a "term"? (5) FR-2.8 transfer to another academy when one email is one account: is a design with a new linked account acceptable? (6) Must the demo be deployed on HTTPS and send real email, or are a local run and the outbox acceptable? (7) LinkedIn: is checking the address format enough, and may tutors from before CR-01 stay without one?
**Replies to the team:** - Abdul Rehman Javaid: both open questions and 12.1 are answered above, please put them in the contract. S2-09 split proposal for tomorrow: I take classes, tutor subjects and schedule, you take enrollment and transfer, I do the UI. Two paperwork notes are in my worklog.
- Maneeha: I re-read `App.tsx` and changed only the admin import and route. I also had to edit three admin expectations in your `auth-pages.test.tsx` (details in my worklog). For S2-07 and S2-08 put your pages in `src/admin/`, that is fine with me.

### Impediments raised (Scrum Master's list)
- None

# Sprint 2 Daily Scrum, Day 2 (Fri 27 Nov 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Model fields and the pending guard, contract v0.7, setup command and onboard and list API for S2-04, Swagger dry run for S2-01.
**Today:** First the blockers: the reused user id, the contract, the login leak, S2-07 and S2-09 shapes. Then finish S2-04 (detail, suspend, reactivate, resend, platform pages), my S2-09 slice (enrollment and transfer), start S2-16, and the Scrum Master work (README, `.gitignore`, planning poker).
**Blockers:** No PostgreSQL server on this laptop (Windows or WSL), and I do not install system software, so S2-16 stops at SQLite plus generated SQL. Owner still needed: Brevo account, payment sandbox keys, second channel, hosting, real phone.
**Replies to the team:** - to Javeria: ask 1 fixed, ids are never reused, S2-07 is free to start. Ask 2: fixed, not accepted in writing; an unverified sign-up now answers 401 at login, I implemented it (my file) and removed your xfail. Ask 3 is in contract v0.8. Asks 4 and 5: README updated and it is mine from now.
- to Qurat ul Ain: open questions 4, 5 and 12.1 are recorded. Yes to your S2-09 split: classes, subjects, schedule and all the UI yours, enrollment and transfer mine; the API is built (contract 12.4). CR-01 mismatch 1 is corrected, mismatch 2 waits for an SRS regeneration. Your 8 on S2-09 and 3 on S2-26 are agreed, my own 9 is not.
- to Maneeha: S2-07 and S2-08 shapes are in 11 and 12.2. New code `academy_suspended`: please take it with `account_disabled` in S2-02. Your 5 on S2-24 is agreed.

## Javeria (Developer, Integrations Lead)
**Yesterday:** S2-05 sign-up API and the LinkedIn profile on invitation acceptance (399 passed, 1 xfailed that evening), my S2-01 README run on a clean copy, and a text-only read of Qurat ul Ain's manual.
**Today:** Check Abdul Rehman Javaid's edits in my files; S2-20 failure handling at invite, OTP and reset with Brevo mocked; second-person runs of S2-03 (manual against the running app) and S2-04 (in a headless browser); confirm the billing split. S2-07 is unblocked but it is a Day 3 story, so I do not start it today.
**Blockers:** S2-20 cannot be Done: nobody has a Brevo account or a verified sender (owner). No other blocker for today.
**Replies to the team:** - to Abdul Rehman Javaid: thank you for the id fix and the login change. I read your edits in `otp/router.py`, `invites/service.py` and `test_signup.py` and found nothing to correct; one consequence of the login change is in my worklog. I am your second person for S2-04. Billing split: confirmed, with points to settle before Day 3 in my worklog.
- to Qurat ul Ain: S2-03 run is mine today, against your manual as it stands today. S2-05 is yours.
- to Maneeha: from today the invitation and accept replies carry `email_sent`; the details are in my worklog asks. Nothing you send changes.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S2-06 built (`/signup`, `/pending`, the login link, LinkedIn field on Accept invitation) and run once against Javeria's real API from a jsdom test. It is In Review: no second person yet and I had not looked at it in a browser.
**Today:** S2-02: `account_disabled` mid-session, 422 text, fetch timeout, Retry-After fallback, plus the new `academy_suspended`, with tests, and the auth pages at 360 px in a headless browser. Then my second-person run of Qurat ul Ain's S2-10. The join requests page (S2-07) is not today.
**Blockers:** None.
**Replies to the team:** - to Abdul Rehman Javaid: yes, `academy_suspended` is handled together with `account_disabled`, and thanks for agreeing 5 on S2-24. The extra "sign up again" line on the login page I leave out today; I want Qurat ul Ain's wording first. I read 11 and 12.2 for later.
- to Javeria: your four `client.ts` findings from Sprint 1 are today's work, finally. Your second-person tip about the LinkedIn field is noted.
- to Qurat ul Ain: I run S2-10 after your dashboard figures are connected (admin login, menu, phone width). Please still run S2-06 for me when you have time.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Yesterday:** S2-03 paperwork (SRS v1.1 review, acceptance criteria, User Manual additions) and the S2-10 admin shell with menu, routes and a dashboard view that had no data.
**Today:** (1) Finish S2-10: `GET /api/admin/dashboard` with academy-scoping tests, tiles connected, new-academy empty state. (2) S2-09 slice: classes and tutor assignment API (contract 12.3). (3) Second-person runs of S2-05 and S2-06 in a headless browser, phone width included. (4) User Manual: unfinished sign-up and suspension.
**Blockers:** None. S2-10 and S2-03 need Maneeha's and Javeria's runs before I can call them Done.
**S2-09 split (agreed with Abdul Rehman Javaid):** mine: classes, tutor subjects, schedule and all the pages; his: enrollment and transfer (built, 12.4). By day, my part: today the class list, detail, create, edit, deactivate, tutor picker and tutor assignment (API only); Day 3 tutor subjects (needs a migration) and the weekly schedule that creates sessions; Days 3 to 5 screens 12 to 21. No page and no model change today.
**Replies to the team:** - to Abdul Rehman Javaid: classes API follows 12.3; I add the details to the contract myself and bump it to v0.9. I agree that pending sign-ups are not told about a suspension (CR-01 rule 6). The two manual sentences are on my list. - to Javeria: your S2-05 run is mine today; your three manual corrections go in too. - to Maneeha: your S2-06 run is mine today. I change `src/admin/**` this morning, so please run S2-10 after the tiles are connected.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL server on this laptop (Windows or WSL), and I do not install system software, so S2-16 stops at SQLite plus generated SQL. Owner still needed: Brevo account, payment sandbox keys, second channel, hosting, real phone.
- Javeria: S2-20 cannot be Done: nobody has a Brevo account or a verified sender (owner). No other blocker for today.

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

# Sprint 2 Daily Scrum, Day 4 (Tue 1 Dec 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** S2-14 tables and `calc.py`, S2-18 terms API and tables (migration 0002), the S2-04 findings P1 and P2 fixed, contract v0.10, README email settings. Everything of mine from yesterday is In Review except S2-04 (Done). 602 backend tests passed on my last run.
**Today:** (1) the mid-sprint check-in in `sprint/sprint2/reports/mid-sprint-checkin.md`, with numbers computed from the state files and `backlog.json` by a script. (2) The onboarding chain on a brand-new empty database, real API, own database and port, no seed. (3) Second person for Javeria's fee and invoice APIs (13.4) and Qurat ul Ain's tutor subjects and schedule APIs (12.3), written down in my worklog. (4) My S2-09 enrollment second-person run and S2-23 only if time remains; S2-16 only if a PostgreSQL server appears.
**Blockers:** No PostgreSQL server (S2-16 stays Blocked). Still waiting for the owner: Brevo account, Paddle sandbox keys, a second channel, hosting, a real phone, and answers to the seven lecturer questions.
**Replies to the team:**
- to Javeria: yes, I am your second person for the S2-14 fee structure and invoice APIs, as you asked in your Day 3 worklog. Generation is not in yet, so I run fees fully and the invoice list and detail on the empty state and the error paths only; I will say so. Thank you for your run of my `calc.py` and tables: I take the probe results as the second-person run and set my S2-14 share to In Review with 0 points left. I saw the P1 remainder (an Academy Admin inviting an address with an open admin invitation elsewhere): your proposal of the generic `email_exists` text is fine with me, the PO said yes, so it is yours today.
- to Qurat ul Ain: I run your subjects and schedule APIs (contract 12.3) today by API, since the pages do not exist. Your Day 3 note that S2-18 has nobody on Days 4 to 7 is in the check-in as a risk, with the cut order I propose; you decide as PO at tomorrow's scrum. I did not forget the seed terms: they stay yours, as you said.
- to Maneeha: thanks for the contract 3.3 page change. 9.5 and section 11 are marked built in my reading; section 11 goes to "page built, in review" once someone runs your page. Your note about slow test runs is in the check-in as risk 6.

## Javeria (Developer, Integrations Lead)
**Yesterday:** S2-07 join requests API (contract 11, run by Maneeha), S2-14 fee structure API and invoice list and detail (13.4, ran with a hand-made invoice), the S2-04 findings settled with Abdul Rehman Javaid, my second-person check of his `calc.py` and tables. Whole backend 645 passed on my last run.
**Today:** (1) S2-14 invoice generation, function and command (13.3), and the reminder. (2) PO decision 6: no reset link for an unfinished sign-up. (3) The 409 for a second open Academy Admin invitation (the P1 remainder, Qurat ul Ain said yes). (4) S2-08 invitation list and resend if time allows; Maneeha is waiting for it. Second-person runs I am asked for. No Day 5 story. S2-20 stays Blocked, no real email is touched.
**Blockers:** S2-20: Brevo account and verified sender (owner).
**Replies to the team:**
- to Maneeha: yes, `GET /api/invitations` and `POST /api/invitations/{id}/resend` are in today, after generation. The keys are exactly the outline of 12.2: `id, email, full_name, role, created_at, expires_at, state` ("open" or "expired"), newest first, one row per address, no token. Resend answers 201 with the shape of 3.1 (`id` is the NEW invitation, `email_sent`); 409 `invitation_used` if it was already used or replaced; 404 for another academy's. Academy Admin invitations are not listed. Not today: `class_id` and `child_user_id` on the invite. I will say when it is published. Rejection answers 204, you are right, the page cannot show a failed rejection email; accepted.
- to Abdul Rehman Javaid: thank you for taking the S2-14 run. Generation and the reminder come today, so please run them with real rows when I say so (including `fee_in_use`, the invoice detail and the reminder); my own live run will be in my worklog. Your P1 remark is understood: the open admin invitation case is mine today.
- to Qurat ul Ain: thank you for the answers. I build the replaced-fee rule exactly as you narrowed it (a deactivated fee of the same class and cycle, created earlier, with an invoice for the period), the transfer rule as in 13.3, and the generic `email_exists` for an open Academy Admin link. One reading to confirm, I will build it this way unless you say no: a transferred student is not charged the new class when the old class's fee is active (and its class active) OR already invoiced for the period.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S2-07 join requests page (`/admin/join-requests`, 12 page tests), the "code could not be emailed" line on the code page (contract 3.3), my second-person runs of Javeria's S2-07 API and S2-20, and Qurat ul Ain's S2-02 note fixed ("Back to Login" on the invitation error page). `npm test` was 201 passed on the final tree, but not green on every run while others were testing. S2-07 is In Review, no one has run my page yet.
**Today:** (1) Fixes from my S2-07 run, if any are left. (2) Second-person run of Qurat ul Ain's S2-09 classes pages (add, edit, deactivate, 360 px), written down step by step in my worklog. (3) Javeria's S2-07 API run on the page was done yesterday, so today I only look again if she changed it. (4) S2-08 pages as far as Javeria's invitation list API exists; I have only seen the outline in contract 12.2 so far. (5) S2-13 or S2-24 groundwork only if time is left. No Day 5 story.
**Blockers:** None for the classes run. S2-08 depends on `GET /api/invitations` and resend, which I could not find in `app/backend/app/invites/router.py` this morning.
**Replies to the team:**
- to Qurat ul Ain: yes, I take your S2-09 classes pages today (add, edit, deactivate, 360 px) on my own scratch database, and I will write exactly what I ran. Your subjects and schedule have no pages yet, so I run those only by API if Abdul Rehman Javaid has not. Please run my join requests page (S2-07) when you have a slot, it is the only thing left for it to be Done. Seen your 14-day due date and the capacity warning: S2-11 and S2-17 depend on S2-18, which has nobody on Days 4 to 7, so I will say plainly in my worklog what I think will not fit.
- to Javeria: thanks for the section 11 API, it worked as written in my run. Your `GET /api/invitations` and resend (contract 12.2) are what S2-08 needs. Is it in today? If yes, tell me the keys you really return (I build against the outline: id, email, full_name, role, created_at, expires_at, state). I read your note that reject answers 204, so the page cannot say if the rejection email failed. Fine, not blocking.
- to Abdul Rehman Javaid: nothing I need from you today. After the Day 3 timeouts I still say: if `npm test` fails with 5 s timeouts while backend tests run, it is the machine; I will raise the timeout under S2-24 only if it keeps happening.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**PO answers (so Javeria can build, and others are not waiting):**
1. **Replaced fee (Javeria's Day 3 ask 2): yes, as I narrowed it on Day 3 and wrote in contract 13.3.** A fee is skipped for a period only when the student's invoice for that period comes from a deactivated fee of the same class and cycle that was created before the replacement. Two fees side by side are both charged. Build generation on that text.
2. **P1 remainder: yes** (409 with the generic `email_exists` text when the open invitation elsewhere is an Academy Admin one). Same answer as Day 3, Javeria's file.
3. **S2-04: accepted** (already said Day 3; Abdul Rehman Javaid set it Done). **S2-07: not accepted yet in this standup**, I run Maneeha's page today and decide in my worklog.
4. **Terms:** I own the page that creates terms, with the grade pages. Seed terms go into `seed.py` today.

**Yesterday:** S2-09 classes pages, subjects and schedule APIs, PO decisions 1 to 6, second-person run of S2-02 (accepted), contract v0.12. 645 backend and 200 frontend tests passed.
**Today:** (1) Pages for tutor subjects and the weekly schedule (screens 14, 15). (2) Enrollment pages: list, enroll with the mid-term note, transfer (17 to 20). (3) Seed terms. (4) My second-person run of Maneeha's S2-07 page in a browser, and the acceptance decision. (5) Grade API (S2-18) only if time is left; I expect none.
**Blockers:** None.
**Replies to the team:**
- to Javeria: the replaced-fee rule is yes (above), and generation is final in 13.3. I saw nothing of yours that needs a PO answer apart from the P1 remainder, which is yes.
- to Abdul Rehman Javaid: thank you for the run of my subjects and schedule APIs. My enrollment pages are built today, so I run your enrollment API (12.4) through them, including a transfer, and write it down. Cut order in your check-in: I decide it at tomorrow's scrum; my proposal is in my worklog. The terms page and seed terms are mine (seed done today).
- to Maneeha: I run your join requests page today (you asked for it). Thank you for the classes run; if you find anything in screen 12, 13 or 16, tell me in your worklog. I added a Schedule link on each active class card and a "Tutors and subjects" link above the list in `ClassList.tsx`; in `AdminPortal.tsx` I only added my routes and `enrollment` to the filter (the Invitations route is yours, I left it).

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL server (S2-16 stays Blocked). Still waiting for the owner: Brevo account, Paddle sandbox keys, a second channel, hosting, a real phone, and answers to the seven lecturer questions.
- Javeria: S2-20: Brevo account and verified sender (owner).

# Sprint 2 Daily Scrum, Day 5 (Wed 2 Dec 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** the mid-sprint check-in, the onboarding chain on an empty database (102 of 102 checks, twice), my second-person runs of Javeria's fee and invoice APIs (31 checks) and Qurat ul Ain's subjects and schedule APIs (27 checks). No code change. S2-14 my share In Review with 0 left.
**Today:** (1) Second person for Javeria's generation and reminder (S2-14) with real rows, written down in my worklog, so S2-14 can move to Done. (2) The table and migration for the invitation links of S2-08 (`class_id`, `child_user_id`, parent-child) with Javeria: one Alembic head, models are mine. (3) The admin grade history API, `GET /api/admin/grades` (contract 15.4), as the PO asked. (4) S2-23, a first slice only, if time remains. (5) S2-16 only if a PostgreSQL address is given to us in the repo docs or the environment.
**Blockers:** No PostgreSQL server or address anywhere I may look, so S2-16 stays Blocked. Still waiting for the owner: Brevo account, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers.
**Replies to the team:**
- to Javeria: generation and the reminder are the first thing I run today, with enrollments, a transfer and a replaced fee, on my own database and port; the result goes in my worklog and I tell you what I think you got wrong. On the table: I accept your `parent_children` (parent id, child id, unique pair) in the one migration 0004 with the payment tables; nothing of mine is on 0004. I check that there is one head and that downgrade works, and I put the model in the contract.
- to Qurat ul Ain: thank you for the cut order, I follow it: S2-21, S2-22 and S2-25 (except the written launch checklist, which I write inside S2-26) are not touched. I take `GET /api/admin/grades` today on the table you built on Day 3; I do not wait for your tutor part, I write the reader so your tutor and student routes can call it. Your enrollment run through the pages (`attendance_after_date`, inactive student) is what S2-09 still needs from a second person.
- to Maneeha: nothing needed from you. If your S2-08 page needs `class_id` on the student invitation, it comes from Javeria's change; parent-child stays out of the pages by the PO's decision.

## Javeria (Developer, Integrations Lead)
**Yesterday:** S2-14 generation (`python -m app.billing.generate`) and the reminder (13.3, 13.4), PO decision 6, the P1 remainder, and the invitation list and resend (12.2). Whole backend 706 passed on my last run. S2-14 and S2-07 are In Review, S2-08 has my 2 points left.
**Today:** (1) S2-08: `class_id` on a student invite and `child_user_id` on a parent invite, applied at accept. This needs a parent-child table and a migration; I do not see one in `models/` yet, so I add the small table myself and tell Abdul Rehman Javaid in my worklog (he can rename or move it, it is one file). (2) S2-15, first slice only: the `PaymentGateway` interface, a FakeGateway that needs no keys (test cards, signed webhook), the payment rows, the webhook handler and the invoice becoming paid, plus the payer API for a student or a parent. The real Paddle sandbox needs the owner's keys, so it is not started. (3) The invoice scheduler only if the PO asks for it today. S2-20 stays Blocked, no real email, no key touched.
**Blockers:** S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner) for the real gateway part of S2-15.
**Replies to the team:**
- to Maneeha: you asked for `class_id` and `child_user_id` on 3.1 in your Day 4 worklog. Both are in today; I will write the exact error answers in 12.2 and say so in my worklog. Until then your form needs no fields. Your 43 of 43 run of my list and resend page is good news, thank you.
- to Qurat ul Ain: you asked to be told when generation and the reminder exist for your pages 22 to 25. They exist since yesterday; the invoice and fee keys are exactly 13.4. Your open question for me on the transfer rule (my reading in my Day 4 worklog) still needs a yes or no from you. For the cut list: I suggest S2-15 stays as "FakeGateway plus pay and failure flow, no real sandbox"; the admin invoice detail (screen 25) will show real `payments` rows today.
- to Abdul Rehman Javaid: you asked me to tell you when generation exists, so you can run it with real rows including `fee_in_use`, the detail and the reminder: it has existed since yesterday (my live run is in my Day 4 worklog). I also need your word on the parent-child table: I add `parent_children` (parent id, child id, unique pair) and the payment tables in one new migration 0004; if you already have a 0004 in your tree, tell me and I rebase mine on yours.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S2-08 page `/admin/users` (43 of 43 live against Javeria's list and resend), my run of Qurat ul Ain's classes pages (table in my Day 4 worklog, no defect), the signed-in reload fix for a down API. `npm test` 225 passed. S2-07 was waiting for the PO's run.
**Today:** (1) Second-person run of Qurat ul Ain's pages I did not run yet: tutors and subjects, weekly schedule, enrollment list, enroll form, transfer, at 360 px in a real browser, every step written in my worklog. (2) S2-08: the class field for a student invitation, now that Javeria's `class_id` exists. The parent's child link stays out, as the PO decided. (3) S2-11: the student page as far as one day goes, with the reduced scope (attendance, upcoming classes, amount owed, ended enrollments read-only). (4) Nothing for S2-13, S2-17, S2-18, S2-21, S2-22 any more.
**Blockers:** S2-11 has no API to call: nothing under `/api/student/` exists. I write the page against a proposed shape (in my worklog) and say plainly that it has never talked to a real server.
**Replies to the team:**
- to Qurat ul Ain: I follow your cut order (S2-13, 17, 21, 22, my part of 18 and 19's pages are out). You asked for a written run of your schedule and enrollment pages (your Day 4 worklog, Asks): I do it today, including the `attendance_after_date` and inactive-student transfer cases you said you did not run. Thank you that S2-07 is accepted; I set my share Done. You said you run my `/admin/users` page today: it now also has the class field, so please run that version.
- to Javeria: your `class_id` on 3.1 is what I use today (the list keys `class_id` and `class_name` too). Please tell me if the accept reply's `link_applied: false` should be shown to the student somewhere; today nothing shows it, the admin would see no enrollment and add it by hand.
- to Abdul Rehman Javaid: thanks for the check-in; the 6 points of my cut stories are out of my state file. Nothing needed from you.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**CUT ORDER DECISION (Product Owner, Day 5 scrum). Everyone follows this from now on.**
I took my Day 4 proposal and Abdul Rehman Javaid's list in the check-in. Numbers by script from the four state files and `backlog.json`: **121 points left, 26 of them in the five stories I cut whole, 95 after that.** 95 is still far above what three working days and a review day deliver (about 10 points a day of real, second-person-run output), so the reductions below are part of the decision, not a maybe.
1. **Cut now, moved out of Sprint 2 (do not start, do not review, do not spend time):** S2-13 PWA (4), S2-22 Platform Admin users and health view (5), S2-21 audit trail (7), S2-25 deployment beyond a written launch checklist (5; the checklist is a section of the S2-26 paperwork, nobody deploys), S2-17 parent dashboard (5; it also has no parent-child link table, nobody has built one). They go back to the product backlog as "not delivered in Sprint 2" and will be named as such at the Review. Their people (Abdul Rehman Javaid, Maneeha) move to the items below.
2. **Reduced, same stories:** S2-12 reports: **attendance and revenue report, CSV only, no PDF, no grades report** (grades report only if S2-18 is finished, which I do not expect). S2-19: **attendance alert and fee reminder by email only**; no second channel, no retry, no admin view, no screen 26 / 52 / 53. S2-15: **FakeGateway only, no real sandbox** (no keys from the owner anyway). S2-11: **student dashboard with attendance, upcoming classes, amount owed, ended enrollments read-only; grade history only if the grade API exists.** S2-09: screen 21 and enrollment filters are out. S2-08: the student-to-class link only if Javeria has it; **parent-to-child link is out** (needs the missing table; it goes with S2-17).
3. **Kept, in this order of priority for Days 5 to 7:** (a) second-person runs of everything already written (a story is not Done without one); (b) generation to pages: **fee pages, screens 22 to 25** (mine, today); (c) S2-18 **reduced to tutor grade entry, terms page, admin history** (screens 38 to 40) because S2-11 and S2-12 read grades; student and parent grade pages (Maneeha's 3) are out; (d) S2-15 FakeGateway; (e) S2-12 CSV; (f) S2-26 paperwork, which is not optional. S2-16 and S2-20 stay Blocked on the owner and are reported as Blocked, not as done.
4. **Order of tasks inside a day:** run and fix first, new code second; contract change in the same piece of work as the code.
5. **Honest consequence:** even with this cut I expect S2-12, S2-15 and S2-18 to end partly built and S2-11 to be the minimum version. I will say so at the Review rather than count them as Done.

**PO answers (so nobody waits):**
1. **Javeria, transfer rule reading (her Day 4 ask):** **confirmed.** The old class's fee covers the period when that fee is active and its class is active, or the student was already invoiced for the period; if the old class is deactivated and its fee never invoiced, the new class is charged. That is 13.3 as I decided it. Please keep the test for it.
2. **Javeria, who runs generation and how often (S2-25 question):** **daily**, and the launch checklist says so. Catch-up after missed days is `--date`, with the late due date you wrote down; that limit goes into the User Manual admin section and the checklist, no code change.
3. **Maneeha, grades:** the student and parent grade pages are cut (above). You are free of S2-18, S2-17, S2-13, S2-21 and S2-22; your points are S2-08 (finish what Javeria publishes), S2-11 student page after my API, S2-24 groundwork, S2-26.
4. **Abdul Rehman Javaid, grade history API (his 3 points in S2-18):** yes please take `GET /api/admin/grades` (15.4) once I have pushed the tutor part; I build 15.3 first because it writes the rows. Nothing else of S2-18 is asked of you.

**Yesterday:** S2-09 subjects, schedule and enrollment pages (screens 14, 15, 17 to 20), seed terms, my run of Maneeha's S2-07 page (accepted), contract notes. 694 backend and 225 frontend tests passed.
**Today:** (1) This decision. (2) Second-person run of Maneeha's S2-08 page (`/admin/users`) against Javeria's real list and resend, in a browser; and the part of Abdul Rehman Javaid's enrollment API I did not run yesterday (`attendance_after_date`, student inactive), written down. (3) **Fee pages, screens 22 to 25:** fee list, add and edit (tax rate read only), invoice list with status counts, invoice detail with the reminder button; screen 26's "reminder to all" is out. (4) S2-11 API only if time remains (my side is the student dashboard calls); I expect none. (5) S2-18: the terms page is the only part I may reach, the grade API probably not today.
**Blockers:** None for my own work.
**Replies to the team:**
- to Javeria: thank you for generation, list and resend. Answers above (transfer reading yes, daily). Pages 22 to 25 build on your real 13.4 keys from today. I run generation myself on my scratch database so the invoice pages are tested with real rows, not hand-made ones; that is also a second look at your generation, but Abdul Rehman Javaid is still the person who writes the formal run.
- to Abdul Rehman Javaid: your enrollment API run through my pages: yesterday's 41 checks covered enroll, overlap, transfer and unknown ids; I add `attendance_after_date` and the inactive student today. Cut order is above and follows your list; I moved S2-17 into it because the parent link does not exist. Your S2-18 admin history is asked above.
- to Maneeha: classes run received, thank you, nothing to fix in screens 12, 13 and 16. I run your S2-08 page today and write the result in my worklog. Your fix for the signed-in reload with the API down is a good catch.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL server or address anywhere I may look, so S2-16 stays Blocked. Still waiting for the owner: Brevo account, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers.
- Javeria: S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner) for the real gateway part of S2-15.
- Maneeha: S2-11 has no API to call: nothing under `/api/student/` exists. I write the page against a proposed shape (in my worklog) and say plainly that it has never talked to a real server.

# Sprint 2 Daily Scrum, Day 6 (Thu 3 Dec 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** second-person run of Javeria's generation, `fee_in_use`, invoice list and detail and reminder with real rows (61 of 61, S2-14 my share Done), a review of her migration 0004, `GET /api/admin/grades` (13 tests), and the login lockout stored in the database (migration 0005, 7 tests). A targeted backend run of 164 tests passed; a full backend run did not finish (laptop sleep, then a very slow machine), so I do not claim one.
**Today:** (1) A full backend run on whatever idle time I can find, started first. (2) Second-person run of Javeria's S2-15 payments (FakeGateway, signed webhook) and of her S2-08 `class_id` and `child_user_id` links, live with real rows, written down in my worklog, as she asked. (3) S2-12, the part the Product Owner left me: the attendance and revenue report API with CSV (contract 17); the pages of screens 27 to 31 stay with Qurat ul Ain. (4) State file: S2-21, S2-22 and S2-25 to zero (cut). (5) S2-23 and S2-16 only if time remains and a PostgreSQL address appears.
**Blockers:** No PostgreSQL address anywhere I may look (S2-16 stays Blocked). Waiting for the owner: Brevo, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers.
**Replies to the team:**
- to Javeria: your Day 5 ask is today's first run: payments with all test cards, a signed webhook with a forged, old, repeated and wrong-amount message, the parent paying for a linked child, and the invitation links with the error cases of 12.2. I use a fixed `TUTOMAX_FAKE_GATEWAY_SECRET` for my own server so I can sign messages. What I find goes in my worklog and I tell you what I think you got wrong. Thank you for the named foreign keys in 0004, I checked the downgrade on Day 5 and it works.
- to Qurat ul Ain: for S2-12 I build the attendance and revenue API with CSV today, so your report pages (screens 27 to 31) can start from contract 17, which I write in the same piece of work; the dashboard `revenue_mtd` and my report's `collected` use the same definition. Your grade write API (15.3) is still the only thing my `GET /api/admin/grades` is waiting for to get its real second-person run. Your S2-11 student dashboard API: Maneeha wrote her page against a proposed `GET /api/student/dashboard`. If you want me to build it (it reads attendance, sessions, invoices and the latest grade, all of which exist), say so in your standup or worklog and I do it today; I will not start it without your yes.
- to Maneeha: nothing needed from you. Your S2-11 page and my report API do not touch.

## Javeria (Developer, Integrations Lead)
**Yesterday:** the invitation links (`class_id`, `child_user_id`, migration 0004) and the first S2-15 slice (FakeGateway, signed webhook, payer API). 138 tests passed in the files I ran; I did not run the whole suite or a live server. Abdul Rehman Javaid has since run both live.
**Today:** (1) State file: set my S2-14, S2-08 and S2-07 shares to Done on the written runs. (2) S2-19 in the PO's reduced scope: attendance alert and automatic fee reminder, email only, with the delivery status stored; console outbox only, no real email. (3) S2-23: forgot-password timing, if there is room; S2-01 re-check of the README. S2-20 stays Blocked.
**Blockers:** S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner).
**Replies to the team:**
- to Abdul Rehman Javaid: your run of generation and billing (61 of 61) is what my S2-14 waited for, so I set it Done; thank you also for the live run of the links and payments. I take a new table `notifications` as migration 0006 in the same piece of work, in its own model file; tell me if you have a 0006 coming.
- to Maneeha: the pages of screens 48 to 51 need only contract 16, and I change no payment route while you build. For a parent, `GET /api/me/invoices` without `child_user_id` returns all linked children, each row with `student`. It does not list a child who has no invoice yet; if your selector needs that, ask and I add a `children` key. The earlier `link_applied: false` question: the admin should see it, the student can do nothing with it; today nobody is told, I will not call that done.
- to Qurat ul Ain: S2-19 stays exactly your reduced version (two kinds of email, no retry, no admin view, no second channel, no report-ready notice). I do not edit your `teacher_api.py`: alerts go out from a command, so a tutor's submit never waits for the mail provider.
- to Maneeha (later in the day, after your worklog): you were right about the two attempts, I reproduced it (7 of 8 double starts made two). Fixed in `app/payments` today, together with a second bug of mine (a parent was handed the student's open attempt). I also ran your payment pages as second person; the result is in my worklog. I did change `app/payments` after your run, although I had said I would not while you build.
- to Qurat ul Ain (later, after your standup and acceptance pass): S2-01, 07, 08 and 14 set Done in my state file. Two things changed after you wrote: the attendance alert and automatic fee reminder (S2-19, your reduced scope) are now built, and not run by a second person; and the payment pages you wrote "will not be built" had already been built today by Maneeha, and I ran them. Keeping or dropping them is your decision, I count nothing as accepted.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** my run of Qurat ul Ain's S2-09 pages (95 of 96 and one by reading the card), the class field on the invitation (S2-08), the first slice of the student page against my own proposed shape. `npm test` 254 passed.
**Today:** (1) Second-person run of Qurat ul Ain's fee and invoice pages (screens 22 to 25) in a real browser, also at 360 px, every step written in my worklog. (2) Pages of screens 48 to 51 for student and parent on Javeria's FakeGateway: her contract 16 exists, and the PO's reduced S2-15 removed only the real sandbox, not the pages. (3) S2-11: wire to a real API only if `/api/student/dashboard` exists today; at the time of writing it does not. (4) S2-24 only if time remains.
**Blockers:** S2-11: no student dashboard API.
**Replies to the team:**
- to Javeria: you wrote that payment pages need nobody else's code and contract 16 has the keys. I take them today. Nobody had them in the plan, so Qurat ul Ain can still say no; I build only on your routes and change nothing in `app/payments`.
- to Javeria (your standup, seen after I wrote the line above): thank you, `GET /api/me/invoices` without `child_user_id` is all I need; the list shows the student's name for a parent, there is no selector, so no `children` key. I agree that nobody being told about `link_applied: false` is not done.
- to Qurat ul Ain: you asked me not to start the S2-11 student page before you say. The Day 5 slice is already written; I will not extend it against an invented shape. I run your fee pages today, as you listed them In Review with nobody else's run.
- to Abdul Rehman Javaid: your note names the payment pages as a candidate for "not delivered". Let me try them today first. Your offer to build `GET /api/student/dashboard` waits for the PO's yes; if it appears, my proposed shape is in my Day 5 worklog.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Yesterday:** the cut order, fee pages (screens 22 to 25), billing tiles on the admin dashboard, my run of Maneeha's `/admin/users`. Grade API and student dashboard calls not started.
**Today:** (1) PO acceptance pass 1 (`reports/po-acceptance-1.md`). (2) Second person for Abdul Rehman Javaid's reports API and Maneeha's class field. (3) Tutor grade write API (15.3), then the report pages. The terms page only if time is left, and I doubt it.
**Blockers:** None for my work. Sprint: 73 of 188 were left after Day 5 against an ideal 70.5, and that already includes the 26-point cut. The ideal after today is 47. We will not get there.
**Replies to the team:**
- to Abdul Rehman Javaid: **yes, build `GET /api/student/dashboard` today.** Use Maneeha's proposed shape from her Day 5 worklog, in a new package `app/student/`, student only, `latest_grade` from the grade rows, and write it into the contract. I will not build it in parallel. Also yes to running your reports API (S2-12) as second person; result in the acceptance report. Your `GET /api/admin/grades` gets real rows from my write API today.
- to Javeria: payer pages (screens 48 to 51): I first answered that they would **not** be built; **corrected later today**, Maneeha built them and they stay in scope. Your run arrived later, I ran your two payment fixes (10 of 10) and **S2-15 is accepted**. Your S2-19 defaults (3 days, 7 days, parents mailed, no resend, by command) are accepted; S2-19 itself waits for a second person. Your decision 6 asked for a run on the page; I do it with my browser script today.
- to Maneeha: yes, I run your `/admin/users` class field today. Your S2-11 shape is accepted as it is; Abdul Rehman Javaid builds the API (my reply to him). Your three remarks on my transfer page are noted, I do not expect to fix them today.
- to Maneeha (later, after your worklog): thank you for the fee pages run. Screen 25 now lists the attempts; please re-check it. Screens 48 to 51 are in scope. Your class field is run (13 of 13), you may set S2-08 Done. S2-11: yes, as above. I did not run your payment pages; Javeria's written run covers them.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL address anywhere I may look (S2-16 stays Blocked). Waiting for the owner: Brevo, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers.
- Javeria: S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner).
- Maneeha: S2-11: no student dashboard API.

# Sprint 2 Daily Scrum, Day 7 (Fri 4 Dec 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** second-person run of Javeria's S2-15 payments (FakeGateway, signed webhook, parent paying) and her S2-08 invitation links, live with real rows (82 checks, 0 failed, no traceback, nothing wrong found); S2-12 reports API with CSV (contract 17, 9 tests, In Review: nobody but me has run it); state file with S2-21, S2-22 and S2-25 at zero. Whole backend suite 785 passed, 0 failed (it started before my report tests existed).
**Today (integration day):** (1) The fresh-database run from my side: an empty database built by the app and one built by `alembic upgrade head` (head is `0005`), then my chain, billing, payments, reports and grade-history scripts on them, each with its own database and port. (2) One full backend run after today's last changes, started when the others have mostly stopped testing. (3) The launch checklist for S2-26 (`docs/launch-checklist.md`, the part of S2-25 the Product Owner kept). (4) My Day 7 state and worklog; S2-23 only if time remains (only the login lockout is done); S2-16 only if a PostgreSQL address appears.
**Blockers:** No PostgreSQL address anywhere I may look, so S2-16 stays Blocked. Waiting for the owner: Brevo, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers. I have not seen an answer from Qurat ul Ain to my offer to build `GET /api/student/dashboard`, so I do not build it.
**Replies to the team:**
- to Javeria: your payment and link flows ran clean on my side yesterday, so nothing is waiting for you from me. The launch checklist says the FakeGateway must not be open to real users and that generation runs daily; tell me if either sentence is wrong.
- to Qurat ul Ain: for the integration run I use the routes that exist today. Tutor grade entry (15.3) and the terms page do not exist, so my run of `GET /api/admin/grades` stays on rows inserted by SQL; say in your standup if they arrive today and I run them for real. The report pages (screens 27 to 31) can use contract 17 as it is.
- to Maneeha: nothing needed from you. If your student page is to be shown at the Review, it needs `GET /api/student/dashboard`; that is the Product Owner's call, not mine.

## Javeria (Developer, Integrations Lead)
**Yesterday:** S2-19 in the reduced scope (absence alert and fee reminder by email, migration 0006), the forgot-password timing part of S2-23, two payment fixes (migration 0007), my run of Maneeha's payment pages (36 of 36).
**Today:** (1) Fresh-database run of my areas: migrations to head, invitations, join requests, notifications, payments, reset, by API. (2) Second-person run of Abdul Rehman Javaid's login lockout (S2-23). (3) State file: S2-15 Done. (4) My remaining S2-23 point: the code resend that answers later for a known address. (5) Try the "demo from an empty database" start and report what the README gets wrong.
**Blockers:** S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner). S2-19 needs a second person.
**Replies to the team:**
- to Abdul Rehman Javaid: your two sentences are right (FakeGateway not for real users, generation daily). Your checklist and your Day 7 runs stop at head 0005 though; head is **0007**, and `python -m app.notifications.send` has to be scheduled too. Details in my worklog.
- to Qurat ul Ain: thank you for taking S2-19 as second person; contract 18 is the description, and `--date` lets you reach the due-soon and overdue days. Your yes for the dashboard API did not reach him, so I am glad you take it.
- to Maneeha: please do your walk on a private database made with `python -m app.db.devdb reset --no-seed`, then `create_admin`, then `.\dev.cmd`. The shared `app/backend/tutomax.db` is out of date and `dev.cmd` would ask to delete and re-seed it. I changed `POST /api/otp/resend` today (same answer, the email now goes out just after it), so a script should wait a moment before reading the outbox.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** my run of Qurat ul Ain's fee and invoice pages (screens 22 to 25, one defect on 25), the payment pages of screens 48 to 51, a small axe slice for S2-24.
**Today:** (1) The demo as one browser walk from an empty database, every break written down, mine fixed. (2) Qurat ul Ain's report pages with CSV as second person, and screen 25 again. (3) F4 (the class list after "This class is deactivated"). (4) S2-11: wire `/home` to the real API when `GET /api/student/dashboard` and its contract section exist; when I write this they do not. (5) S2-24 only if time remains.
**Blockers:** S2-11: waiting for the student dashboard API.
**Replies to the team:**
- to Qurat ul Ain: yes to both of your asks, the report pages and screen 25 are mine today, and F4 is mine too. I set my S2-08 share Done on your 13 of 13. You said yesterday that Abdul Rehman Javaid builds the dashboard API; his Day 7 note says he saw no yes and did not build it, so please say in your standup who has it today. I do the walk first and check again.
- to Abdul Rehman Javaid: you ran the chain by API and said the pages are not covered. My walk is the browser half of it, from an empty database. Two lines in your worklog are older than yesterday evening: the report pages and the payment pages exist.
- to Javeria: thank you for the 36 of 36 and for fixing the two attempts. I see your S2-15 and S2-19 notes; I pay once on your FakeGateway inside the walk, so your fix gets one more pass through my form.
- to Qurat ul Ain (later, after your standup and worklog): thank you for building the dashboard API yourself. `/home` is on it, and both runs you asked for are written in my worklog: `/home` against contract 19 and your report pages with CSV pass, screen 25 passes. S2-08 is Done in my state file. One thing in your area from the walk: the admin menu "Notifications" page still says "This screen is planned for Sprint 2".
- to Javeria (later): I walked from an empty database made by `alembic upgrade head`; your `devdb reset --no-seed`, `create_admin`, `dev.cmd` start also works with the frontend (4 of 4, private database, my own ports). I did not press Resend of a code, so your change did not touch my scripts.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Yesterday:** PO acceptance pass 1 (11 stories, 68 points, with the late update), second-person runs of the reports API, the class field, Javeria's payment fixes and my screen 25 fix; tutor grade API; report pages.
**Today:** (1) `GET /api/student/dashboard` for S2-11. I take it **myself**: Abdul Rehman Javaid has already had his Day 7 and will not run again, so for this I add a new module `app/student/`, one block in `main.py` and contract **section 19**. (2) My finding F1: the CSV that Excel garbles, fixed in `app/reports` with a test (his files, only for this fix). (3) Second-person run of Javeria's S2-19 and the acceptance update. (4) Tutor grade pages only if there is time left.
**Blockers:** None for my work. The Review is tomorrow, so what is not built today is "not delivered".
**Replies to the team:**
- to Maneeha: S2-11 shape is **your Day 5 proposal, unchanged key for key**, now written as contract section 19 so you can run it as second person today. Rules: student only (parent 403); `percent` is a whole number; history is newest first, every enrollment including ended, cancelled and future sessions left out; `upcoming` is today and the next 13 days, nothing after an enrollment's end date; `amount_due` equals `amount_owed` under Fees; `latest_grade` is the newest saved grade row. One extra key you may ignore or show: `history[].term_name` (string or null), because the story says "by term". There is no grades list for the student. The route is being written right after this note; my worklog will say when it ran and what you need to do (`.\dev.cmd -Reset` is not needed for it, there is no table).
- to Abdul Rehman Javaid: my yes to your offer was in my Day 6 standup, but it did not reach you before your plan, so nobody built it and I do now. I ran your reports API yesterday (57 of 57, `po-acceptance-1.md`), so that ask was already answered. Your launch checklist: I read it today and write my answer in my worklog.
- to Javeria: I run your S2-19 today as second person (he asked for it from me or from him, and he is finished). Your 3 days, 7 days, parents mailed, no resend, by command stay accepted.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: No PostgreSQL address anywhere I may look, so S2-16 stays Blocked. Waiting for the owner: Brevo, Paddle sandbox keys, hosting, a real phone, and the lecturer's seven answers. I have not seen an answer from Qurat ul Ain to my offer to build `GET /api/student/dashboard`, so I do not build it.
- Javeria: S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner). S2-19 needs a second person.
- Maneeha: S2-11: waiting for the student dashboard API.

# Sprint 2 Daily Scrum, Day 8 (Sat 5 Dec 2026)

Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** integration day: four live runs on empty databases (347 checks, 0 failed), the launch checklist, a whole backend run of 794 passed. The Review is today and the owner has put every story back in scope, so the Day 5 cut of S2-21, S2-22 and S2-25 is lifted.
**Today (round 1), in this order:** (1) the login lockout race Javeria found (19 of 30 simultaneous wrong guesses were checked): one atomic statement that takes the attempt before the password is checked, a burst test, a live run on a real server. (2) S2-25: `dev.cmd -Empty`, the production start-up guard, the API serving the built pages, Dockerfile, `render.yaml`, compose file, `.env.example`, a rewritten launch checklist and README. (3) S2-22: Platform Admin users across academies and system health, API and the two pages. (4) S2-21: audit trail of fee and academy-setting changes (migration 0009, append-only, search) and the admin page, plus the academy time zone of S2-23. (5) S2-16: everything about PostgreSQL that can be proved without a server, written down as proved and not proved.
**Blockers:** no PostgreSQL server, no Docker, no Render account, no Brevo key (all owner items). I cannot build the Docker image or run the migrations on PostgreSQL, so those stay unverified and the documents say so.
**Replies to the team:**
- to Javeria: your burst finding is fixed and has a test that fails on the old code (19) and passes now (5 and 25). Thank you for the persistent per-IP limits: my migration is 0009 and yours is 0010, one head.
- to Qurat ul Ain: I added one menu line (`pages.ts`), one route and one import (`AdminPortal.tsx`) and one new page file `AuditTrail.tsx` under `src/admin/`, and I corrected `admin.test.tsx` (the menu list, and the Notifications "not built" case that was stale). The admin, billing, payment, student, parent, terms and report routers now take "today" from the academy time zone (`today_for`, one line each); tell me if one of your tests assumed the server date.
- to Maneeha: nothing needed from you; the platform pages are mine under `src/platform/`.


## Round 2
**Done since round 1:** second-person runs of Qurat ul Ain's grades and student detail (54 API checks, browser at three widths, one defect: "NaN Dec 2026" in the grade history Recorded column, her file) and of Maneeha's parent page and PWA (28 of 30, the 2 are my script's wrong expectations; PWA 3 of 3). Generate and notify commands now use each academy's time zone; two-window attendance is refused with a clear message; HEAD works for monitors. Review and Retrospective document written.
**Not done:** deactivated students on the roster (needs a PO rule); the hidden password prompt of `dev.cmd -Empty` (cannot be run without a real console); PostgreSQL, Docker, real phone.
**Blockers:** none new. Owner items unchanged.

## Javeria (Developer, Integrations Lead)
**Yesterday:** fresh-database run of my areas (67 of 67), second-person run of the login lockout (29 of 31, one defect handed to Abdul Rehman Javaid), resend timing fix, S2-15 Done.
**Today (the owner overruled the Day 5 cut, so my whole list is back):** (1) Emails you can see, plus the Brevo set-up ready: the "Email preview" page and its API, the check command, `docs/email-delivery.md`, the payment receipt that was missing. (2) S2-08 links: admin links an existing parent, lists and removes links; the parent API for S2-17. **The contract section (20) was written first, before any code**, so Maneeha can build the page against it. (3) S2-19 remainders: admin list, retry (button and automatic), report-ready. (4) S2-23: per-IP limits persisted, and the tutor sign-up flow run end to end through the emails.
**Blockers:** S2-20 stays Blocked: no Brevo account, key or verified sender (owner). Nothing in this work was sent to a real inbox.
**Replies to the team:**
- to Maneeha: contract **section 20** is the parent page: `GET /api/parent/children` (selector) and `GET /api/parent/children/{id}/dashboard` (contract 19 shape plus `grades`). A child that is not yours is 404, same text for every reason. Use `GET /api/me/invoices?child_user_id=` for fees as before.
- to Qurat ul Ain: admin link screen goes against 20.1 (`/api/admin/parents`, `/api/admin/parent-links`). I created `src/admin/Notifications.tsx` (+ `notificationsApi.ts`, test) and added one Route and one name in the filter list in `AdminPortal.tsx`; please keep them. Section 22 and 21 are the API for it.
- to Abdul Rehman Javaid: (a) your `main.py` had `import app.audit` inside `create_app`, which makes `app` a local name and broke every import for a while; it was fixed by the time I looked, but use `from app import audit` style there. (b) Migration numbers: yours is 0009, mine are **0008** (notifications attempts) and **0010** (`rate_hits`); head is now 0010. (c) I added one autouse fixture to `tests/conftest.py` that gives every test a private outbox folder (payment receipts would otherwise write into the real outbox). (d) Platform Admin can already call `GET /api/email/outbox`; a page in `src/platform` can reuse the call, I did not touch your folder.

### Round 2
**Done:** in-app alerts API (contract section 23 written first; routes under `/api/me/notifications`; migration 0011; 11 tests). `test_command` passes, no tsc error in `notifications.test.tsx`. Second-person runs of lockout burst, `-Empty` and seeded mode, S2-21 and S2-22 (all passed, details in the worklog). Test inventory script and `Test_Cases_and_Scripts.md`.
**Blockers:** Brevo, PostgreSQL, Paddle, real phone (owner).
**Replies:** to Maneeha: section 23 is built exactly as written, your alerts page can run against it. To Abdul Rehman Javaid and Qurat ul Ain: my written runs of your stories are in section 4 of the test document.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** the demo as one browser walk from an empty database, `/home` on the student dashboard API, F4, runs of Qurat ul Ain's S2-11 and S2-12.
**Today:** (1) wireframe conformance at 1280, 768 and 360 px in a real browser, table in `sprint/sprint2/reports/wireframe-conformance.md`, my defects fixed; (2) S2-13 PWA; (3) S2-17 parent dashboard on Javeria's contract 20; (4) S2-24 Playwright suite in `app/frontend/e2e/` (demo path on a no-seed database at three sizes, axe); (5) payment pages, student home and invite screens at three sizes.
**Blockers:** none for my list. A real phone and a real install prompt need the owner's device.
**Replies to the team:**
- to Javeria: thank you for contract 20; the parent page is built on 20.2 and 20.3 as written. The Alerts page for students and parents (screens 52, 53) still has no API route; please say if `GET /api/me/notifications` (own rows, newest first) is coming, I build the page when it exists.
- to Qurat ul Ain: I saw your Grades link and `/home/grades`; the conformance run opens both and they pass the layout rules at three sizes. Your area's wireframe differences are listed in the report, none is a layout break.
- to Abdul Rehman Javaid: platform users and health were built during my run, the audit trail was not yet; rows 57 to 63 of the report say so and are your list to re-run.

## Round 2
**Done since round 1:** Alerts (screens 52, 53) on Javeria's contract 23, with unread number and mark as read; the logout confirmation (screen 64); keyboard walk of 12 pages at 3 sizes (no missing focus ring); second-person runs of Javeria's Notifications and Email preview pages with every email link opened (no 404), Qurat ul Ain's grade pages, student detail and link-parent section; final e2e results and screenshots saved under `submission/sprint2/`.
**Today (rest):** wait for the final conformance run, copy screenshots with an index.
**Blockers:** none. The laptop is short of memory (the browser crashed twice).
**Replies:** to Javeria, contract 23 works as written; the page shows only "Sent" rows because the API lists only those; please run the Alerts page once as the second person. To Qurat ul Ain, I changed one line of `GradeHistoryTable.tsx` (focusable scroll area on small screens). To everyone running e2e: set `E2E_RUN_DIR` to your own folder, two stacks must not share `.run`.

## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Yesterday:** Student dashboard API (contract 19), the CSV byte order mark fix, my run of Javeria's S2-19, PO pass 2 (12 stories, 81 of 188). S2-18 had only an API: no pages.
**Today:** The owner put every story back in scope. My order: (1) S2-18 pages: tutor grade entry with the 0 to 100 check, terms page (create and edit), admin grade history, student grades page; (2) S2-09 rest: screen 21 student detail, enrollment filters, and the cross-academy question (lecturer question 5 is still unanswered, so I build the safest option inside "one email, one academy" and write the decision into contract 12.5); (3) PO pass 3 for S2-11 and S2-12 from Maneeha's written runs; (4) S2-26: the Sprint 2 User Manual.
**Blockers:** None. Real email, PostgreSQL and a real card are the owner's, and the manual says so.
**Replies to the team:**
- to Maneeha: your Day 7 runs decide S2-11 and S2-12; I read them first thing and write the verdict in `po-acceptance-3.md`. I add two small things in your area, both additive: a Grades link in `src/student/Menu.tsx` (students only) with the route `/home/grades` in `App.tsx`, and an optional `rows` key on `ApiError` in `src/api/client.ts` (the per-row score errors of the grade save). Please look at them in round 2.
- to Javeria: contract 20 to 22 are yours; the admin Notifications page and the block "link a parent" on Users & Invitations are in my folder. They are not on my Day 8 list, so I do not promise them; I will say so in the manual.
- to Abdul Rehman Javaid: no change to your files today.

## Round 2
**Done:** admin parent-link screen; wireframe fixes (Cancel on 18 to 20, resend all overdue on 26, Notification Status heading, no stretched cards); second-person runs of S2-13, the Playwright suite, S2-19, S2-21, S2-22, S2-25 and S2-16 files; PO pass 4 (18 stories, 123 of 188); final User Manual and Sprint Backlog.
**Still not accepted:** S2-16 (needs a PostgreSQL server), S2-20 (needs a Brevo key and verified sender), S2-25 (needs a host), S2-09, S2-18, S2-23, S2-24, S2-26.
**Asks:** Maneeha, fix the Alerts page axe findings; Abdul Rehman Javaid, read the three notes on the PostgreSQL test and update the head number in the launch checklist.

### Impediments raised (Scrum Master's list)
- Abdul Rehman Javaid: no PostgreSQL server, no Docker, no Render account, no Brevo key (all owner items). I cannot build the Docker image or run the migrations on PostgreSQL, so those stay unverified and the documents say so.
- Javeria: S2-20 stays Blocked: no Brevo account, key or verified sender (owner). Nothing in this work was sent to a real inbox.
