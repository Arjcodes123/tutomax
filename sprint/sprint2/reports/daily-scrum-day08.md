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
