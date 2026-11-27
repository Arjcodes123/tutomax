## Qurat ul Ain, Day 10 (Sat 14 Nov 2026, Sprint Review and Retrospective)
**Done:**
- `sprint/reports/po-acceptance-final.md`: amended (header and "Amendment, Day 10"). S1-17 ACCEPT (+8) on Maneeha's and Javeria's written lines. S1-15 stays NOT accepted (reasons below). Final: **18 of 19 stories = 98 of 103 points (95 percent)**. Sprint Goal: MET.
- `sprint/reports/sprint-review-prep.md`: numbers, sections 1, 3, 4 and the Q and A updated to 98 of 103 and to the new S1-15 / S1-17 status.
- `sprint/planning/sprint2-candidates.md`: finalised with section E, recommended order for the 6 Dec deadline, commit line (70 points), cut line, deferred list, dependencies, questions for week 1.
- `sprint/standups/day10/Quratulayn.md`, this worklog, `sprint/state/quratulayn.json` (S1-17 Done).
- No code changed (freeze).

**Tests/verification:** `python -m pytest -q` 209 passed (87 s); `npx tsc -b` clean; `npm test` 65 passed (3 files); `npm run build` passes (index-QyhSgl2q.js 305.08 kB, same bundle as Maneeha's Day 9 preview). I ran no browser today and started no server. Totals computed in code (90 + 8 = 98; 98 / 103 = 95 percent; Sprint 2 cumulative column).

**Why I did not accept S1-15:** Abdul Rehman Javaid has not written Done (no Day 10 note from him yet, state still In Review) and said himself that only Javeria's line plus his decision closes it; the README was followed only by its author (no second person, no literal clone, no git repo); the Swagger buttons were never clicked (Javeria confirms the dry run is still not done); some logins in Javeria's run were scripted; 390 px by one person. Her per-part lines are good evidence and I say so. If Abdul Rehman Javaid closes it before the review I add one line to the report and we are at 103. I will not count it on hope.

**Why I did accept S1-17:** the condition I wrote on Day 9 (one line from Maneeha or Javeria after my Day 8 change) is met twice, with specifics, in their own tabs. Written gaps: Correct marks, 360 px and cancelled/inactive class (pytest only) were not run by a second person after the change. Same standard as for S1-14.

**Problems hit:** pytest took 87 s with other people's runs on the machine. A shell heredoc failed on quotes again, so I wrote the two Day 10 files with the editor. I did not do the planned "watched run" of parts 5 and 6 with a second person yet; I will not write it as done before it happens.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: your decision on S1-15 before the review, in writing, and who counts as the "new teammate" for the README.
- Javeria: the Swagger dry run if you have time after the retro.
- Everyone: tell me in your worklog if anything changed after your last test run (nothing changed on my side).
**Plan for tomorrow:** Sprint 2 planning (not part of this run): start from section E of the candidates file.
**Hours:** worked 3 of 4 planned (frozen day)

### Sprint Review: my part (about 3 minutes, demo parts 5 and 6)
What I demo: one browser profile, `localhost`, one backend seeded for 12 Nov, API restarted just before, signed out between users.
1. **Part 5, teacher dashboard (S1-12, S1-13, S1-14).** Sana logs in, `?today=2026-11-12`. Tiles (1 / 7 / 3 / 8), Mon to Fri week grid, next session link, then a session detail with the roster where Fatima Zahra shows "Upcoming" (enrollment starts mid-term, FR-2.5) and ended enrollments show "Ended". Then the phone-width stacked list (in a 360 px frame, since window resize does not work on our setup). I say: only seed data exists, nobody can create classes until the admin dashboard in Sprint 2.
2. **Part 6, attendance (S1-17).** Open session 4, everybody defaults to Present, mark two Absent, Submit, "Attendance Saved" 4 present / 2 absent, then "Correct marks" and save a correction. Then Imran's session 24: "You're not assigned to this class." (FR-3.3). Then Friday's session: "has not happened yet", sheet locked. Re-seed afterwards.
3. **PO close:** the acceptance table. 18 of 19 stories, 98 of 103 points, history 69, 90, 98. I name the one story not accepted (S1-15) and why, and the list of things nobody verified (real phone, screen reader, PostgreSQL, real Brevo, literal clone, Swagger buttons).

**PO decision on the Sprint Goal: MET.** Every role can log in (five roles, real redirects, four of them to a placeholder except the tutor); an invited person can activate, verify with OTP and recover a forgotten password (Abdul Rehman Javaid and Javeria each clicked the whole chain in a real browser, including the lock, countdown and 429 texts); and a Tutor lands on a working dashboard with schedule and roster (S1-12 to S1-14 accepted on Maneeha's and my runs). The stretch work is accepted too: attendance, hardening, tests and dev tooling. What I do not claim: S1-15 closed, a deployed system, or anything real for the other four portals.

### Retrospective input
**3 went well**
1. Accepting only with a second person's written line. It felt slow and a bit annoying on Day 7 (69 points), but it made the number honest and it moved people: S1-11, S1-14, S1-17 and S1-18 all got their lines because I wrote down exactly what I needed. The number went 69, 90, 98 without me bending a rule.
2. Saying no to scope on Day 4. I wrote the refused list (grades, other dashboards, PWA, payments) and added only hardening and one SRS feature. Nobody lost a week to half-built Sprint 2 things, and review findings became tracked work instead of being forgotten.
3. Reviews found real bugs early. Javeria's and Abdul Rehman Javaid's reviews found the concurrent invite 500, the OTP responses and the session revocation gap; Maneeha's Chrome review found the 19 px link and the focus issue. The test counts (209 and 65) grew with the findings.

**3 to improve**
1. I was the bottleneck on acceptance, and I had a conflict: my own story, my own acceptance. I did the big passes on Day 7 and Day 9 instead of story by story, so the evidence came in late and S1-15 and S1-17 were still open on the last day. I also closed my Day 9 report before teammates' Day 9 notes existed.
2. Estimates and the backlog. Our first estimates were too generous, we were far ahead of the burndown on Day 1 and the backlog nearly ran empty, then Day 3 went up (31 to 42) because of the stale database and port clashes. I added 23 points on Day 4 by guesswork. My Sprint 2 list is again guesses until the team estimates it.
3. Our test environment. Shared `localhost` cookie and shared dev key, colliding ports and scratch folders (`d9/outbox`), no real phone, no screen reader, no Playwright, window resize not working. Too much of "verified" means "verified in an iframe by someone in their own tab".

**2 action items for Sprint 2**
1. (Me as PO, with Abdul Rehman Javaid) Accept per story, in the same week it is built: a "second-person run" column on the board, a named reviewer on the first day of every story, and my accept note next to the story the same day. No big pass in the last two days. For my own stories the reviewer is chosen at planning, not by me at the end.
2. (Team, planning day) Estimate Sprint 2 with Planning Poker using our measured pace, commit about 70 points and write the cut line before starting (section E of `sprint2-candidates.md`): admin data first, payment started early, PWA as the safe filler. Ask the lecturer the four open questions (PWA offline, payment gateway for test mode, second notification channel, CSV or PDF) in week 1, not in week 3.
