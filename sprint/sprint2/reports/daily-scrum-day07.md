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
