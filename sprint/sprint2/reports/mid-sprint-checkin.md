# Mid-sprint check-in, Sprint 2 Day 4 (Tue 1 Dec 2026), by Abdul Rehman Javaid (Scrum Master)

Written during Day 4 from the four state files (all say "updated: Day 3", so they show the end of Day 3), the Day 3 worklogs and the code as it stands. The numbers come from a script (`arj_numbers.py` in the session scratchpad) that reads `sprint/sprint2/backlog.json` and `sprint/sprint2/state/*.json`; nothing below was added up by hand. When someone updates a state file later today the numbers move, and the Day 4 burndown is compiled after that.

## Where we are
- Scope: 188 points, 26 stories, 8 working days. Ideal line: 117.5 at the end of Day 3, 94.0 at the end of Day 4.
- **Work-left view** (sum of `points_remaining`): **130** left after Day 3, which is **12.5 above ideal**. The recorded burndown is 188, 163, 148, 130.
- **Done-by-DoD view** (a story counts only when every owner's entry is Done, so a second person has run it): **30** points are Done (S2-02, 03, 04, 05, 06, 10), **158 are not**. The gap of 28 points is the already written part of 7 stories that are not Done: S2-01, 07, 09, 14, 18 (waiting for a second person or only partly built) and S2-16, 20 (Blocked on the owner).
- Stories by state: 6 Done, 2 In Review (S2-01, S2-07), 3 In Progress (S2-09, 14, 18), 2 Blocked (S2-16, S2-20), 13 To Do.
- Pace so far: 19.3 points a day on the work-left view, 10.0 a day on the Done-by-DoD view. Sprint 1 accepted 9.8 a day. So the honest pace is Sprint 1's pace, and the work-left number flatters us.
- To finish at zero we need 26 points a day (work-left) or 31.6 a day (Done-by-DoD) over Days 4 to 8. At today's pace we end at about **33 left (work-left) or 108 left (Done-by-DoD)**. The projection is a straight line; real days 6 and 7 are heavier than days 1 to 3, so it is optimistic.

| Person | Points left (their share) | Open stories |
|---|---|---|
| Abdul Rehman Javaid | 34 | S2-09 (3), S2-12 (5), S2-14 (1), S2-16 (4, Blocked), S2-18 (1), S2-21 (5), S2-22 (3), S2-23 (5), S2-25 (5), S2-26 (1), S2-01 (1) |
| Javeria | 35 | S2-14 (3), S2-15 (12), S2-19 (10), S2-08 (3), S2-20 (2, Blocked), S2-23 (2), S2-07 (1), S2-26 (1), S2-01 (1) |
| Maneeha | 34 | S2-08 (5), S2-11 (3), S2-13 (4), S2-17 (5), S2-18 (3), S2-19 (3), S2-21 (2), S2-22 (2), S2-24 (5), S2-26 (1), S2-07 (1) |
| Qurat ul Ain | 27 | S2-09 (3), S2-11 (5), S2-12 (8), S2-18 (5), S2-24 (3), S2-26 (3) |

Qurat ul Ain also has the pages for screens 22 to 26 (PO decision, Day 3) with no points moved to her, so her 27 is too low.

## Target for today: onboarding chain with no seed data
Result of my run on a brand-new empty database (details in my Day 4 worklog): **the API chain works.** Platform admin created by command, academy onboarded, first admin accepts the invitation and verifies, tutor signs up by academy code and is approved, a tutor accepted by invitation, classes, terms, a student invited and enrolled: 102 of 102 checks passed, twice (once on a database created by the app, once on one built by `alembic upgrade head`), no traceback in either server log. **Not covered:** the browser. Several steps have no page yet (below), so "works with no seed data" is true for the API and for the pages that exist, and not yet for an admin who has to do it all by clicking.

## What is built, what is not (chain view)
| Step | API | Page |
|---|---|---|
| Platform admin sets up academy, first admin invitation | Built, run | Built |
| First admin accepts, OTP, dashboard with empty state | Built, run | Built |
| Tutor sign-up by code, waiting page, admin approves or rejects | Built, run (two people) | Built (Maneeha's page, not yet run by a second person) |
| Tutor by invitation with LinkedIn profile | Built, run | Built |
| Admin invites students, parents, tutors from a screen; pending invites, resend | `POST /api/invitations` only; list and resend (12.2) not built | None (S2-08) |
| Link student to class at invitation, parent to child | Not built (12.2) | None |
| Classes add, edit, deactivate | Built, run | Built |
| Tutor subjects, weekly schedule | Built, run (by me today) | Maneeha's standup suggests pages are arriving; I did not run them |
| Enrol and transfer inside the academy | Built, my own run only | Pages arriving (Qurat ul Ain) |
| Terms | Built | None, nobody owns the page except Qurat ul Ain (with grades) |
| Fee structures, invoices list | Built, run (by me today) | None yet (screens 22 to 26) |
| Invoice generation, reminder | Generation not built; the reminder route appeared today (Javeria), I did not run it | None |

## Risks
1. **Capacity (very high).** 130 left, 26 a day needed, 10 a day delivered on the DoD view. Days 5 to 7 carry S2-08, 11, 12, 15, 17, 19, 21, 22, 23, 25, 13, 24 on top of the unfinished S2-09, 14, 18. This is the plan that the Day 1 capacity warning described; it has not got better.
2. **Review queue.** Five stories are written (in part) and wait for a second person (S2-01, 07, 09, 14, 18). Every person already has a long list, so review time competes with new code. Today the queue shrinks only if each of us writes a run (mine below: S2-14 API, S2-09 subjects and schedule, the onboarding chain).
3. **Everything that needs the owner (high, not in our control).** See "Owner-side blockers".
4. **Qurat ul Ain is overloaded (high).** PO, S2-09 rest, S2-11, S2-12, S2-18 (5 points, nobody else on the grade API), and the fee pages. She carries about 27 listed points plus the unpointed fee pages and her PO acceptance work.
5. **Billing generation (high).** S2-14 has the rules (13.3) but no code that issues an invoice. S2-12 reports, S2-15 payment and S2-19 fee reminders all need an invoice to exist. Javeria builds generation today or tomorrow; S2-15 starts late.
6. **Tests are slow and flaky under load (medium).** The backend suite takes 8 to 10 minutes while teammates work; the frontend suite had random 5 s timeouts on Day 3. A broken full run is not a signal until it is repeated.
7. **Simultaneous requests on SQLite (low).** Terms overlap, fee name check and two same-instant enrollments can pass together. PostgreSQL would answer these properly with locks, but PostgreSQL has not run (below).

## Decisions
- **Scope cut order if we are still above the line at the end of Day 5 (Scrum Master proposal, Qurat ul Ain decides as PO).** In this order: S2-13 PWA (4, depends on pages and lecturer question 1), S2-22 Platform admin user and health view (5), S2-21 audit trail (7), S2-17 parent dashboard (5), S2-25 deployment beyond a written checklist (5, needs hosting from the owner anyway), the second channel and retry/admin view of S2-19 (the attendance alert and fee reminder by email stay). That is up to 40 points and still leaves S2-08, 09, 11, 12, 14, 15, 18, 20 and the paperwork. Nothing is cut yet; the decision is due at Day 5's scrum.
- **Do not add scope.** No stretch story this time.
- **A story is Done only after a second person has run it and written down what they ran.** Unchanged. State files use In Review until then.
- **Order of work, Days 5 to 7:** generation (S2-14) before payment (S2-15) and reports (S2-12); grade API (S2-18) before student and parent dashboards (S2-11, S2-17); invitation list and resend (S2-08 API) before its page.
- **Test reruns:** if a full test run fails in code you did not touch, run it again once before reporting it (already the practice).
- **Contract:** `docs/api-contract.md` stays the single place for shapes; I keep its version line and changelog in step with every change today.

## Cut or at risk
| Story | State | Why it is at risk |
|---|---|---|
| S2-16 PostgreSQL | Blocked, 4 left | No PostgreSQL server. Alembic works on SQLite, SQL for PostgreSQL only generated. Without the owner's server this stays Blocked and the story cannot be Done honestly. |
| S2-20 Brevo | Blocked, 2 left | No account, no verified sender, so no real email has ever been sent. Failure handling is done and run by Maneeha. |
| S2-15 payment | To Do, 12 | Needs generation first; a real sandbox needs keys from the owner. FakeGateway first is the plan; the real sandbox part is at risk. |
| S2-19 notifications | To Do, 13 | Second channel undecided (lecturer question 3), depends on S2-14 and S2-20. |
| S2-18 grades | In Progress, 11 | Only my terms API exists; the grade API and four sets of pages are not started. |
| S2-12 reports | To Do, 13 | Depends on S2-09, 14 and 18; PDF export is new ground. |
| S2-24 quality | To Do, 8 | A real phone and Playwright are part of it; no phone so far. |
| S2-09 transfer to another academy | Design only | Waits for lecturer question 5. |
| S2-13, 21, 22, 23, 25 | To Do | The cut candidates above. |

## Owner-side blockers (what only the owner or the lecturer can give)
1. **PostgreSQL server** (S2-16, S2-23, S2-25): any server I can connect to, or permission to install one. Until then PostgreSQL is not tested at all.
2. **Brevo account and verified sender** (S2-20, S2-19): the only way a real email is sent.
3. **Paddle sandbox keys** (S2-15): without them the payment is FakeGateway only.
4. **Twilio (or another second channel)** (S2-19): if the lecturer says in-app is not a channel.
5. **Hosting with HTTPS** (S2-25): a domain or a host to deploy to.
6. **A real phone** (S2-24, NFR-1): nobody has tested on one. A 360 px browser window is not the same.
7. **Lecturer answers**, seven questions (sprint planning record): (1) PWA shell enough? (2) which test gateway, is a fake one enough? (3) second channel, does in-app count? (4) grade range and what a term is (we use 0 to 100 and a date range per academy; terms need a page and a seed)? (5) transfer to another academy as a new linked account? (6) HTTPS and real email at the demo, or local run and outbox? (7) LinkedIn format check enough, and may pre-CR-01 tutors stay without one? Each answer unlocks or removes work: (1) saves S2-13 if "no", (2) and (3) set the size of S2-15 and S2-19, (5) is the only thing that stops the rest of S2-09.

## Plan to the review (Sat 5 Dec)
Day 4 (today): chain on an empty database (done for the API), second-person runs, S2-08 invitation list API, generation start. Day 5: S2-08 pages, S2-14 generation finished and run by a second person, S2-18 grade API, cut decision. Day 6: S2-11, S2-12, S2-15 (FakeGateway), PO acceptance pass 1. Day 7: integration day, fresh database run by everyone, hardening. Day 8: review, retrospective, submission documents.
