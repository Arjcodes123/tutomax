## Qurat ul Ain, Day 9 (Fri 13 Nov 2026)
**Done:**
- `app/frontend/src/teacher/Schedule.tsx` line 64: the "Next session" class link now has class `tap-link` (min 24 px). Maneeha measured it as "Math 101" 59x19; on 13 Nov the next session is Physics 7, same element.
- `sprint/reports/po-acceptance-final.md`: ACCEPT or REJECT per story with the second-person source. Result: 17 accepted = **90 of 103 points** (Day 7: 69). New ACCEPTs: S1-11 (8), S1-14 (8), S1-18 (5). REJECT (not yet): S1-15 (5, Abdul Rehman Javaid not Done, demo script not rehearsed) and S1-17 (8, my Day 8 changes not run by anyone else).
- `sprint/reports/sprint-review-prep.md`: numbers refreshed (90/103, 209 and 65 tests, section 3 status per story, burndown caveat, Q and A).
**Tests/verification:** `python -m pytest -q` 209 passed; `npx tsc -b` clean; `npm test` 65 passed; `npm run build` passes. Real Chrome, own new tab on 127.0.0.1:5175, backend 8012, private DB and outbox seeded for 2026-11-13, `TUTOMAX_DEMO_MODE=1`: logged in as the seeded tutor, schedule in a 360 px iframe, no horizontal overflow (343), next-session link 56x24 px. I stopped my backend and Vite by pid and checked that nothing listens on 8012 or 5175; tab closed.
**Problems hit:** one bash heredoc failed on quotes, so I wrote the report with the editor. Only Maneeha's Day 9 standup existed when I did the pass, so the report uses worklogs up to Day 8.
**Not verified:** the fix on a real phone, Maneeha re-measuring it herself, anything of other people's Day 9 work.
**Blocked on:** None
**Asks (for teammates):**
- Maneeha or Javeria: one line that you ran the Attendance pages after my Day 8 changes (S1-17, +8 points).
- Abdul Rehman Javaid: set S1-15 Done only after the demo script walk, then tell me and I amend the report (+5).
**Plan for tomorrow (Day 10):** amend the final report if lines arrive, rehearse demo parts 5 and 6 with a second person watching, freeze exceptions only, demo and retro notes.
**Hours:** worked 4 of 4 planned
