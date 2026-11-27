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
