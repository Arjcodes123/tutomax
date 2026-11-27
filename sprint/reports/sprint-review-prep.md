# Sprint 1 Review preparation (Product Owner), written Day 8, numbers refreshed Day 10 (Sat 14 Nov 2026)

Author: Qurat ul Ain (PO). Status: FINAL, refreshed Day 10 morning after the Day 9 worklogs of Abdul Rehman Javaid, Javeria and Maneeha. Number of record: 98 of 103. It becomes 103 only if Abdul Rehman Javaid writes S1-15 Done
before the review (+5, see the amendment in `po-acceptance-final.md`). Companion files:
`sprint/reports/po-acceptance-final.md` (final verdict per story; the Day 7 file is the history), `sprint/reports/demo-checklist.md` (Abdul Rehman Javaid's click-by-click script),
`sprint/planning/sprint2-candidates.md`.

## 1. Sprint goal and what we can honestly claim
Goal (backlog): every role can log in, activate an invited account, verify with OTP and recover a forgotten password, and a Tutor lands on a
working dashboard showing schedule and roster. Stretch stories added Day 4: attendance entry, security hardening, browser tests/a11y, dev DB lifecycle.

Final PO pass, Day 10: **18 of 19 stories ACCEPTED = 98 of 103 points (95 percent).** History: Day 7 69, Day 9 90, Day 10 98. S1-17 (8, my story) was accepted
this morning on written second-person lines from Maneeha and Javeria for the Attendance pages after my Day 8 change. One story is not accepted: S1-15 (5, Abdul Rehman Javaid's story: end to end,
README, demo script). Two people rehearsed the demo script and wrote it down, but Abdul Rehman Javaid has not closed it, the README was followed only by its author, the Swagger buttons were never clicked
and the 390 px list was done by one person. The reason is missing closure evidence, not missing code (section 3). Of the original 80 points 75 are accepted; of the 23 stretch points all 23.
**Sprint Goal: MET** (PO decision). Say it this way in the review: "built" and "accepted" are different columns. We count a story only when its Definition of Done is met,
including a second person who ran it and wrote it down.

## 2. What to demo, per story (about 10 minutes, order from `demo-checklist.md`)
| Part | Story | What the audience sees | SRS / screens | Who | Risk |
|---|---|---|---|---|---|
| 1 | S1-03, S1-10 | Login page; wrong password gives "Incorrect email or password. Please try again."; same text for an unknown email | FR-1.1, NFR-3; screens 01, 02 | Abdul Rehman Javaid / Maneeha | Do not repeat 5 times (lockout 15 min) |
| 2 | S1-03, S1-09 | Role redirect (tutor to teacher dashboard, admin to placeholder), HttpOnly cookie, sign out | FR-1.5, FR-1.6, NFR-13 | Maneeha | none |
| 3 | S1-05, S1-06, S1-08 | Admin invites through the API page (no admin UI yet), invite link read from the outbox file, set password, wrong then right OTP, land on empty teacher dashboard; reusing the link shows the expired screen | FR-1.3, FR-1.4, FR-1.1; screens 05, 06 | Javeria | S1-11 pages now clicked by Abdul Rehman Javaid and Javeria; the hourly 429 text and 360 px not clicked |
| 4 | S1-07, S1-11 | Forgot password (neutral message), reset link from the outbox, one-time use, log in with the new password | FR-1.1; screens 03, 04 | Javeria | same as part 3 (clicked by Abdul Rehman Javaid and Javeria on Day 8) |
| 5 | S1-12, S1-13, S1-14 | Week grid Mon to Fri, summary tiles, session detail with roster (Active / Ended / Upcoming), phone-width list | FR-3.6, FR-2.5, FR-2.7; screens 33, 34, 41 | Qurat ul Ain | needs `?today=2026-11-12` and a fresh seed |
| 6 | S1-17 | Take Attendance, default Present, submit, confirmation counts, correct marks; a future session says so up front; another tutor's class gives "You're not assigned to this class." (ACCEPTED Day 10) | FR-3.1, FR-3.3, FR-3.4, NFR-2, NFR-4; screens 35, 36, 37 | Qurat ul Ain | marks stay in the DB: re-seed before the demo |
| 7 | S1-01, S1-02, S1-15, S1-16, S1-18, S1-19 | Under the hood: `pytest` (209, re-run Day 10), `npm test` (65, re-run Day 10), `npm run build`, API contract v0.6, burndown | NFR-3, NFR-4, NFR-9, NFR-12 | Abdul Rehman Javaid | do not run the full suite live (about 90 s) |

Demo rules I want: one browser profile, sign out between users. The cookie is shared by every port on the same host (it bit me again on
Day 8: my session on 127.0.0.1:5175 was logged out while another tab used 127.0.0.1:5176). Seed for 12 Nov, restart the API right before the demo.

## 3. What is NOT done, and why (say this before anyone asks)
| Item | Status | Why |
|---|---|---|
| S1-11 invite/OTP/forgot/reset pages | ACCEPTED Day 9 | Abdul Rehman Javaid and Javeria clicked every flow in a real browser on Day 8. Not clicked: hourly 429 text, 360 px |
| S1-14 teacher dashboard UI | ACCEPTED Day 9 | Maneeha ran screens 33, 34, 41 at 360 px in her own tab (Day 8). Her 19 px link finding is fixed (24 px, measured Day 9) |
| S1-17 attendance | ACCEPTED Day 10 (8 pts) | My own story, so accepted only on others' lines: Abdul Rehman Javaid backend sign-off, Maneeha ran the Attendance pages after my Day 8 change (hint, future alert, keyboard mark, submit), Javeria ran sessions 4, 24, 19. Not run after the change: Correct marks (Maneeha), 360 px, cancelled/inactive class (pytest only) |
| S1-18 tests / a11y / mobile | ACCEPTED Day 9 (Abdul Rehman Javaid sign-off with documented gaps) | No screen reader, no real phone, contrast not measured with a tool, Tab walk by hand only on login and attendance, no Playwright |
| S1-15 end-to-end, README, demo script | NOT accepted (5 pts, Abdul Rehman Javaid In Review) | Abdul Rehman Javaid walked README and parts 0 to 6 (Day 8, 9); Javeria wrote an independent line per part (Day 9). Open: Abdul Rehman Javaid has not set Done, README never followed by a second person, Swagger buttons never clicked, no literal git clone (no git repo), 390 px list by one person |
| Admin UI for invitations ("admin can resend") | not in Sprint 1 | Admin dashboard is Sprint 2. Resend = a new invite to the same email cancels the old link (API only) |
| Real email | not done | Console/outbox backend. The Brevo adapter is a spike tested with mocks only and is outside the burndown |
| PostgreSQL / Alembic | not done | SQLite in dev, code avoids SQLite-only features. Sprint 2 |
| Grades (FR-3.2), student/parent/admin dashboards, reports, PWA, payments, notifications | not started | Sprint 2 or later by the backlog. I refused to pull them in on Day 4 (`scope-change-day04.md`) |
| Never tested by anyone | | real phone, screen reader, truly parallel submits, PostgreSQL, a real Brevo call, a literal fresh clone |

## 4. Burndown story
- Ideal line: 103 down to 0 over 10 days (10.3 per day). Actual remaining effort reported by the team (`reports/burndown.md`):
  103 at start, 61 (D1), 31 (D2), **42 (D3)**, 23 (D4), 15 (D5), 4 (D6), 3 (D7).
- We were far AHEAD of the ideal line from Day 1 (61 against 92.7 ideal). Reasons: the first estimates were generous (stories
  that "normally take 2 days" were done in one), and the Pacing rule had to be added after Day 2 to stop silent pulling of future work.
- Day 3 went UP (31 to 42): the stale `tutomax.db` and port clashes cost three people time, and reviews added rework. Say it plainly: rework
  found by review, not scope creep.
- Day 4 scope change: I added 23 points (S1-16 to S1-19, total 80 to 103) because the team was ahead and review findings should be tracked
  work. The baseline is stated, so the chart stays honest.
- Caveat to show: "remaining effort" (3 points on Day 7) is NOT "not accepted" (34 points on Day 7, 13 on Day 9). Effort says coding is nearly finished;
  acceptance said only 69 points met the Definition of Done on Day 7; on Day 9 it was 90 and on Day 10 it is 98. As PO I report the acceptance number. The gap closed from 34 to 5 points once the second-person runs were written down.
- Velocity: 98 accepted points of 103 planned in 10 days, 4 students, about 4 focused hours per day, reduced capacity on D3, D4, D7, D8. Do NOT plan Sprint 2 on 103:
  it contains stretch review work and hardening. I would use 60 to 70 accepted points per 10 working days as a planning number (Sprint 2 is about 15 working days, still plan below the raw sum), to be revised after the retro.

## 5. Likely lecturer questions and answers
**Scrum**
- *Who is Product Owner, who is Scrum Master?* Qurat ul Ain (PO, also a developer, orders the backlog and accepts), Abdul Rehman Javaid (Scrum Master, also backend lead). Maneeha and Javeria are developers. Everyone codes; a student team has no dedicated roles.
- *Is it a conflict that the PO accepts her own work?* Yes, I noticed it. Rule I applied: I do not accept my own stories alone; a second person must run them and write it down (S1-17 stayed open until Maneeha and Javeria wrote their lines on Day 9; S1-14 likewise).
- *Why was scope added mid-sprint?* The team was ahead of the burndown. I added only hardening, tests, dev tooling and one SRS-backed feature (S1-17), kept the Sprint Goal untouched, and wrote the refused list (grades, other dashboards, PWA, payments) in `scope-change-day04.md`.
- *What is your Definition of Done?* PROTOCOL.md: code run, tests pass, build passes, page checked against its wireframe, matches the SRS, no secrets, worklog note, nobody broken, plus peer review.
- *Which ceremonies did you hold?* Planning (`sprint-planning-meeting.md`), daily scrum (standup files and `daily-scrum-dayNN.md`), mid-sprint check-in Day 5, Review and Retrospective on Day 10. Honest note: standups are written, not spoken.
- *Why only 18 of 19 stories accepted?* Sections 1 and 3. S1-15 lacks the owner's close and a second README follow. No partial credit.
- *What is the increment?* Working auth for the five roles and the tutor portal with schedule, roster and attendance. It runs locally with `dev.cmd`; it is not deployed.
- *Velocity?* Section 4: planned 103, accepted 98 after the Day 10 pass (69 on Day 7, 90 on Day 9); 103 only if Abdul Rehman Javaid closes S1-15.
- *What went wrong, what changes?* Shared cookie and port clashes, backlog nearly empty three days before the end (generous estimates), acceptance evidence arriving late. Retro proposals (Day 10): personal ports in the README, a "second-person run" column on the board, estimate with the team's measured pace.

**Traceability (SRS to story to evidence)**
| SRS | Story | Evidence |
|---|---|---|
| FR-1.1 login, reset | S1-03, S1-06, S1-07, S1-10, S1-11 | backend tests, Abdul Rehman Javaid real runs, Javeria e2e test, Chrome idle-expiry run (Day 7) |
| FR-1.2 five roles | S1-02, S1-12 | models; seed has all five roles |
| FR-1.3 no self-registration, admin invites | S1-05 | accept body has no academy or role; invite endpoint admin-only (tests). Admin UI not built |
| FR-1.4 invite attaches academy and role | S1-05 | accept test, Abdul Rehman Javaid run on 8065. "Class or child" attachment not built (Sprint 2) |
| FR-1.5 RBAC | S1-03, S1-13 | a 403 test for every tutor endpoint |
| FR-1.6 portal per role, FR-1.7 platform portal | S1-09, S1-10 | role redirect; only the tutor portal is real, the others are placeholders |
| FR-2.5 enrollment starting or ending mid-term | S1-12, S1-13, S1-14, S1-17 | seed has an ended and an upcoming enrollment; roster shows Active/Ended/Upcoming; attendance skips Upcoming |
| FR-2.6, FR-2.7 academy scoping | S1-02, S1-13, S1-17 | other-academy session answers 404; e2e test |
| FR-3.1 tutor marks attendance | S1-17 | tests; Chrome runs (Maneeha, me) |
| FR-3.3 tutor blocked from other classes | S1-13, S1-17 | 403 with the screen 37 text |
| FR-3.4 history, not only the latest entry | S1-17 | `attendance_history` rows (5 first marks + 2 changes in my Day 7 run). Per-term views not built |
| FR-3.6 own schedule and roster | S1-13, S1-14 | screens 33, 34, 41 |
| NFR-3 hashed passwords | S1-03 | argon2id in the seed. HTTPS not used in dev |
| NFR-4 server-side role and academy checks | S1-03, S1-13 | tests |
| NFR-13 idle expiry | S1-03 | Chrome run with a 1 minute timeout |
| NFR-1 mobile, NFR-2 simple tutor entry | S1-14, S1-17, S1-18 | 360 px measured in a desktop browser; no real phone |
| NFR-12 separate email logic | S1-08 | `EmailService` interface, backend chosen by environment |
| NOT covered in Sprint 1 | | FR-2.1 to 2.4, 2.8, FR-3.2, 3.5, FR-4 to FR-8 entirely, NFR-5 to NFR-11 only partly |

**Technical**
- *Why FastAPI and SQLite?* The stack is fixed by the course protocol; SQLite is for dev only, no SQLite-only features, PostgreSQL in Sprint 2.
- *Is it secure?* argon2, HttpOnly cookie, server-side role and academy checks, lockout, OTP and IP limits. Known gaps are in README section 8 (in-memory counters, per-email lockout, timing difference on forgot password).
- *Why `?today=`?* Seed data is week based; the demo clock works only with `TUTOMAX_DEMO_MODE=1` (exactly `1`) and is closed in normal mode (Javeria and Abdul Rehman Javaid probed it).
- *Real email?* No, outbox JSON files. Brevo is a spike.

## 6. PO work, Day 8 and Day 9 (details in my worklogs)
- Maneeha's findings 3 and 4 fixed (`teacher/Attendance.tsx`, `teacher/AttendanceHome.tsx`, two new tests); the `skipForbidden` and focus change checked in real Chrome (own tab, backend 8012, Vite 5175, private DB).
- Day 9: Schedule.tsx next-session link now `tap-link` (24 px, measured at 360 px in Chrome), final acceptance in `po-acceptance-final.md`, numbers here refreshed (90 of 103, 209 backend tests, 65 frontend tests, build OK).
- Open for Day 10: the missing S1-15 and S1-17 lines, rehearse parts 5 and 6 with a second person watching, freeze exceptions only.
- Day 10 morning: amended `po-acceptance-final.md` (S1-17 accepted, S1-15 not, Sprint Goal met), re-ran the suites (209 / 65 / build OK), finalised `planning/sprint2-candidates.md` with a recommended order. No code changed.
