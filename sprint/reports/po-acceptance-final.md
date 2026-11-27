# Product Owner final acceptance pass, Day 9 (Fri 13 Nov 2026, integration day), AMENDED Day 10 (Sat 14 Nov 2026)

**FINAL NUMBER OF RECORD (Day 10): 18 of 19 stories = 98 of 103 points (95 percent).** S1-17 is now ACCEPT (+8). S1-15 stays NOT accepted (5 points).
See "Amendment, Day 10" at the end. The Day 9 text below is kept as written (history); where it says 90 or 17, the amendment overrides it.

Product Owner: Qurat ul Ain. Same rule as Day 7: ACCEPT only when every scenario is evidenced AND the Definition of Done is met,
including a second person who ran it and **wrote it down**. I do not accept my own stories alone. I use only what is written in
worklogs up to Day 8 plus my own runs today. Teammates' Day 9 notes were not written when I closed this report (only Maneeha's
standup existed). If a Day 9 line arrives for S1-15 or S1-17, I amend this file before the freeze (see "What would change a verdict").

## Evidence collected today (mine)
- Fixed the Math 101 link target (`app/frontend/src/teacher/Schedule.tsx`: the "Next session" link now has class `tap-link`, min 24 px high).
  Real Chrome, own tab, 127.0.0.1:5175 with backend 8012, private DB and outbox, seeded for 2026-11-13, `TUTOMAX_DEMO_MODE=1`:
  schedule in a 360 px iframe, no horizontal overflow (scroll width 343), the next-session link measured 56x24 px (it was 19 px high).
  On 13 Nov the next session is Physics 7, not Math 101, so I measured that link; it is the same element. Both of my processes are
  stopped (nothing listens on 8012 or 5175), tab closed.
- `python -m pytest -q`: **209 passed**. `npx tsc -b` clean, `npm test`: **65 passed** (3 files), `npm run build` passes.

## Written second-person sign-offs found (who, where)
| Story | Second-person line | Source |
|---|---|---|
| S1-09 | Javeria: all five roles, logout, 403, logged-out redirect (own tab 5273). Also mine (Day 7) | worklogs/day08/Javeria.md, po-acceptance-day07.md |
| S1-10 | Abdul Rehman Javaid text check against screens 01, 02, 07, 08 (Day 4), my Chrome run of screen 07 | worklogs day04, day07 |
| S1-11 | Abdul Rehman Javaid real-browser click-through (8071) incl. the 429 fix and OTP lock text; Javeria second click-through (5273) | worklogs/day08/ARJ.md, Javeria.md |
| S1-14 | Maneeha, own tab, screens 33, 34, 41 at 360 px, clean layout, one finding (the link, fixed today) | worklogs/day08/Maneeha.md |
| S1-17 | Abdul Rehman Javaid backend sign-off (Day 7); Maneeha Chrome review of the UI (Day 7, approve). NO line yet for my Day 8 changes | worklogs day07, day08 |
| S1-18 | Abdul Rehman Javaid "signed off with the gaps written down" (Day 7); gaps listed by Maneeha Day 8 | worklogs day07, day08 |

## Verdicts

| Story | Pts | Verdict | Reason |
|---|---|---|---|
| S1-01 Repo skeleton | 3 | **ACCEPT** | unchanged from Day 7; 209 tests run today; Abdul Rehman Javaid's clean-copy walk (no .env, defaults work) strengthens it |
| S1-02 DB models | 5 | **ACCEPT** | unchanged; PostgreSQL never run (Sprint 2) |
| S1-03 Auth API | 8 | **ACCEPT** | unchanged; idle expiry seen in Chrome on Day 7 |
| S1-04 API contract | 2 | **ACCEPT** | unchanged |
| S1-05 Invitation and accept | 5 | **ACCEPT** | unchanged; now also seen in two browser runs (Abdul Rehman Javaid, Javeria) |
| S1-06 OTP | 5 | **ACCEPT** | unchanged; browser: wrong code, lock text, resend countdown, Resend after the cooldown (Abdul Rehman Javaid) |
| S1-07 Forgot / reset | 5 | **ACCEPT** | unchanged; browser run by Abdul Rehman Javaid and Javeria (neutral text, one-time link, old password refused) |
| S1-08 Email service | 3 | **ACCEPT** | unchanged; Javeria's `send_safe` (5 tests) covers a mail outage; Brevo stays outside the acceptance |
| S1-09 Frontend shell | 5 | **ACCEPT** | two written second-person runs exist (Javeria, me). Javeria's role logins were scripted in the page, not hand typed; fine for role and redirect checks |
| S1-10 Login and error pages | 5 | **ACCEPT** | unchanged; screen 08 also seen in Javeria's run (student on `/teacher/dashboard` gets Access denied) |
| S1-11 Invite, OTP, forgot, reset pages | 8 | **ACCEPT** (was REJECT) | the two things I asked for exist: Abdul Rehman Javaid's written sign-off after the 429 fix, and a real-browser click-through of invite, OTP with countdown, wrong and locked codes, forgot, reset and used-link screens (Abdul Rehman Javaid and Javeria, separate tabs and DBs). Open and written down: the hourly 429 text (jsdom only), 360 px not clicked, the admin "resend" text points to a screen that does not exist until Sprint 2 |
| S1-12 Models and seed | 5 | **ACCEPT** | unchanged; I seeded two fresh DBs today without error |
| S1-13 Tutor API | 8 | **ACCEPT** | unchanged |
| S1-14 Teacher dashboard UI | 8 | **ACCEPT** (was REJECT) | Maneeha wrote the line I asked for (own tab, 360 px, screens 33, 34, 41, no overflow). Her only finding (19 px link) is fixed and I measured 24 px today. Caveat: she has not re-measured the fix herself; low risk, a one-class change |
| S1-15 End-to-end and docs | 5 | **REJECT (not yet)** | strong progress: Abdul Rehman Javaid walked the README on a clean copy (found and fixed the missing install step), clicked demo parts 3 and 4, rewrote `.gitignore`. But it is Abdul Rehman Javaid's own task, his state is still "In Review, 1 point left", the full demo script has not been rehearsed end to end (parts 1, 2, 5, 6, 7 by a second person), and there was no literal git clone (there is no git repo). I will not accept ahead of the owner |
| S1-16 Security hardening | 5 | **ACCEPT** | unchanged |
| S1-17 Attendance entry | 8 | **REJECT (not yet)** | my story. Backend signed by Abdul Rehman Javaid, UI reviewed by Maneeha on Day 7. But I changed the UI on Day 8 (future-session alert, hint wording, two tests) and no other person has run those changes; scenario 5 (cancelled or inactive class) is pytest only. Accept when Maneeha or Javeria writes one line that they ran the Attendance pages after the Day 8 change |
| S1-18 Browser tests, a11y, mobile | 5 | **ACCEPT** (was REJECT) | my Day 7 condition was Abdul Rehman Javaid's re-check plus the gaps written down; both exist. Gaps stay in the review: no Playwright (Vitest + RTL + axe, which the story allows), no screen reader, no real phone, contrast not measured with a tool, Tab walk by hand only on login and attendance |
| S1-19 Dev DB lifecycle | 5 | **ACCEPT** | unchanged; not covered: real Ctrl+C, `-Reload`, port 8000 with the real DB |

## Final count (computed in code from the table)
- ACCEPT: 17 stories = **90 of 103 points**. REJECT (not yet): S1-15 (5) and S1-17 (8) = **13 points open**.
- Change since Day 7 (69): S1-11 +8, S1-14 +8, S1-18 +5 = +21.
- Original 80-point backlog (S1-01 to S1-15): 75 accepted. Stretch 23 points (S1-16 to S1-19): 15 accepted.
- 90 / 103 = 87 percent of committed points accepted.

## Sprint-level criteria (backlog, 5 items)
1. Invite to dashboard: **Met** in a real browser (Abdul Rehman Javaid and Javeria chains) plus Javeria's e2e test.
2. Exact wrong-password text and expired screens: **Met** (Abdul Rehman Javaid saw the wrong-password text and the used-invite and used-reset screens; I saw session expired).
3. Tutor sees only own classes: **Met**.
4. argon2, HttpOnly, idle expiry: **Met**.
5. Tests and build pass (209 / 65 / OK) and the README was followed on a clean copy by Abdul Rehman Javaid; the demo script rehearsal is still open (S1-15). **Mostly met.**

## What would change a verdict (before the freeze or on Day 10)
- S1-15 to ACCEPT: Abdul Rehman Javaid marks it Done and writes that the demo script was walked, with a second person on parts 5 and 6 (mine, I can be the one watched). Total 95.
- S1-17 to ACCEPT: one written line from Maneeha or Javeria for the Attendance pages after Day 8. With both, 103 of 103.

## Still not verified by anyone (say it in the review)
Real phone, screen reader, truly parallel submits, PostgreSQL, a real Brevo call, a literal git clone, the hourly 429 text in a browser.

---

# Amendment, Day 10 (Sat 14 Nov 2026, morning, before the Sprint Review)

Product Owner: Qurat ul Ain. Same strict rule. New written lines since the Day 9 close: Maneeha (worklogs/day09/Maneeha.md, standups/day10/Maneeha.md),
Javeria (worklogs/day09/Javeria.md), Abdul Rehman Javaid (worklogs/day09/ARJ.md, reports/integration-report-day09.md). Abdul Rehman Javaid has written nothing for Day 10 yet
and `state/ARJ.json` still says S1-15 "In Review, 1 point left" (Day 9). Own run today: `python -m pytest -q` 209 passed (87 s), `npx tsc -b` clean,
`npm test` 65 passed, `npm run build` passes (same bundle name as Maneeha's Day 9 preview). No code changed after the freeze. I ran no browser today.

## S1-17 Attendance entry (8 pts): ACCEPT (was REJECT, not yet)
The one thing I asked for on Day 9 was a written line from Maneeha or Javeria that they ran the Attendance pages after my Day 8 change. There are two, from two people:
- **Maneeha** (Day 9, own tab, 127.0.0.1:5176, backend 8014, demo date 12 Nov): attendance list shows the new hint text; session 19 (Fri 13 Nov) shows "This session has not happened yet ... so attendance cannot be taken until that day." with Mark all present and Submit disabled; session 6 (today) has no warning, arrow key marks the first student Absent (5 present, 1 absent), Submit gives "Attendance Saved" 5 / 1, focus moves to the confirmation panel, "Back to Schedule" and "Correct marks" shown.
- **Javeria** (Day 9, own tab, localhost:5273, backend 8013, IP limits on): session 4 two students Absent, Submit, "Attendance Saved" 4 / 2; session 24 (Imran's class) "You're not assigned to this class."; session 19 "has not happened yet", sheet locked.
- Plus Abdul Rehman Javaid's backend sign-off (Day 7), Abdul Rehman Javaid's own Day 9 run of part 6 (session 4 submit and correction 5 / 1, session 24, session 19) and my Day 7/8 runs.
Why this is enough and what it is not: the future-session alert, hint wording and keyboard mark were run by someone other than me after the change; the save, the 403 screen and the correction were run by three people. Not run by anyone after the Day 8 change: 360 px on the attendance pages, and scenario 5 (cancelled or inactive class, 422) which is pytest only (same as Day 7, I accepted other stories on tests for server-only paths). Javeria did not look at the hint wording and Maneeha did not click "Correct marks"; between them and Abdul Rehman Javaid every part of the story has a second person. Written down, not hidden.

## S1-15 End-to-end and docs (5 pts): NOT ACCEPTED (stays REJECT, not yet)
What the evidence supports: Abdul Rehman Javaid walked the README on a clean copy (Day 8, found and fixed the missing install step) and ran demo parts 0 to 6 end to end in Chrome (Day 9); Javeria wrote one line per part for an independent run with IP limits on (Day 9) and clicked the three never-clicked items (429 texts, Resend after the countdown, platform-admin invite not possible). Scenario "walk the demo script: invite, activate, OTP, login, dashboard, logout, forgot, reset all work" is therefore evidenced by two people. That half I would accept.
Why I still do not accept:
1. **The owner has not closed it.** Abdul Rehman Javaid wrote on Day 9: "Status stays In Review ... Done when Javeria writes her rehearsal line. If it is not there on Day 10 morning, I do not mark it Done." Her line is there, but Abdul Rehman Javaid has not written his decision (no Day 10 file, state still In Review, 1 point left). Javeria herself left the decision to him ("S1-15 needs only your decision whether two people ran it is met"). I do not accept ahead of the owner, same rule as Day 9.
2. **The README scenario ("a new teammate follows it") was done only by its author.** Abdul Rehman Javaid wrote the README and walked it on a clean copy. Nobody else followed it from scratch; Javeria and Maneeha used their own private setups. There was no literal git clone (no git repo) and the new `.gitignore` is untested.
3. **Javeria's deviations:** Swagger "Try it out" buttons not clicked by anyone (Abdul Rehman Javaid and Javeria both used `fetch` from the /docs page); some logins were scripted (part 3 step 4, Sana in part 5); 390 px list not done by her; part 7 not run; "Correct marks" not clicked. Abdul Rehman Javaid did the 390 px view.
4. **Honest conflict:** I said on Day 9 that I would be the one watched on parts 5 and 6. That watch has not happened and I will not write it as done.
It is a documentation and process story with working code underneath; the 5 points are missing for closure evidence, not for a defect. Hard rule for the board: S1-15 moves to Done only when Abdul Rehman Javaid writes it. If he does before the review, I add one line here and the total becomes 103 of 103. Until then the number of record is 98. In Sprint 2 it is a 2-point close-out (Swagger dry run, a README follow by someone other than Abdul Rehman Javaid, fresh clone once a repo exists).

## Verdict table, changed rows only
| Story | Pts | Verdict Day 9 | Verdict Day 10 |
|---|---|---|---|
| S1-17 Attendance entry | 8 | REJECT (not yet) | **ACCEPT** |
| S1-15 End-to-end and docs | 5 | REJECT (not yet) | **REJECT (not yet)**, reasons above |
All other 17 rows unchanged.

## Final count (computed in code)
- ACCEPT: 18 stories = 90 + 8 = **98 of 103 points (95 percent)**. Not accepted: S1-15 = **5 points**.
- Original 80-point backlog (S1-01 to S1-15): 75 accepted (all but S1-15). Stretch 23 points (S1-16 to S1-19): **23 of 23 accepted**.
- History: Day 7 69, Day 9 90, Day 10 98.

## Sprint-level criteria after the amendment
1 to 4: **Met** (unchanged). 5 (tests and build pass, README explains how to run everything): tests 209 / 65 and build pass today; README followed by its author only. **Mostly met.**

## Sprint Goal: MET (PO decision, Day 10)
Goal: every role can log in, activate an invited account, verify with OTP and recover a forgotten password, and a Tutor lands on a working dashboard showing schedule and roster.
Evidence: S1-03, S1-05, S1-06, S1-07, S1-09, S1-10, S1-11, S1-12, S1-13, S1-14 all ACCEPT, each run by a second person in a real browser (login and role landing for every role, full invite to OTP to dashboard chain by Abdul Rehman Javaid and Javeria, forgot and reset, tutor schedule and roster). Wording to stay honest: "log in" is real for all five roles, but only the tutor has a real portal; the other four land on placeholders (that is Sprint 2 and was never in the goal). The unaccepted S1-15 is documentation and rehearsal closure, not part of the goal.

## Still not verified by anyone (say it in the review)
Real phone, screen reader, truly parallel submits, PostgreSQL, a real Brevo call, a literal git clone, the Swagger buttons, auth pages at 360 px, attendance pages at 360 px after the Day 8 change.
