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
