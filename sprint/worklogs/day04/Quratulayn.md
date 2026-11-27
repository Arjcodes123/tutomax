## Qurat ul Ain, Day 4 (Fri 6 Nov 2026)
**Done:**
- S1-14 teacher UI in `app/frontend/src/teacher/`: `api.ts` (typed wrappers for the 3 real endpoints), `dates.ts` (local-date helpers, no UTC shifts), `Schedule.tsx` (screen 33 week grid on desktop, screen 41 stacked day list below the `md` breakpoint, summary tiles, next session link, previous/this/next week buttons, cancelled sessions struck through with a "Cancelled" label, empty week, error state with "Try again"), `SessionDetail.tsx` (screen 34: title like the wireframe, roster table with enrollment status, cancelled and inactive-class notices, empty roster, 404 message, "Take Attendance" button present but disabled until S1-17), `TeacherPortal.tsx` (menu My Schedule / Attendance / Grades with the last two disabled, routes `dashboard` and `sessions/:id`, fallback redirect).
- `app/frontend/src/App.tsx`: minimal edit in Maneeha's file, the `/teacher/*` placeholder now renders `TeacherPortal`. Told Maneeha in the standup.
- `sprint/planning/scope-change-day04.md` (reasons, refusals, S1-17 acceptance criteria).
**Tests/verification:** `npm run build` passes (tsc and vite). Real run: private DB via `TUTOMAX_DATABASE_URL` (freshly seeded), uvicorn on 8012, Vite on 5175 with `API_TARGET`. Logged in as the seeded tutor and opened `/teacher/dashboard` in Chrome: tiles (0 today, 7 this week, 3 classes, 8 students), next session link, week grid Mon-Fri with real sessions. Clicked a session: roster of 7 Active students and the disabled Take Attendance button. Probed session ids 1-39 with the cookie: 200 for mine, 403 for 22-27 (another tutor), 404 for 28 and up (other academy or missing). Opening session 22 in the SPA redirected to Access Denied (screen 08). A 375px iframe of the dashboard showed the stacked list with no horizontal overflow (scrollWidth equals clientWidth; the iframe was not a real phone). I stopped only my two processes (8012 and 5175). Not tested: clicking previous/next week, the error and Try-again state, a real phone. I did not rerun pytest today because I changed no backend code.
**Problems hit:**
- A long shell command with several heredocs failed to parse and created nothing, so I used the file editor instead.
- The server clock says Sun 15 Nov, so "this week" is the week of 9 Nov and "sessions today" is 0. Fine for tests, odd for a demo.
- A teammate's Chrome tab (port 5174) was in my tab group, I left it alone.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: no review findings for S1-13 were in the repo yet, so there was nothing to answer. Please review `teacher_api.py` and glance at the teacher UI.
- Maneeha: check my one edit in `App.tsx`, say whether the teacher menu should move into `AppLayout`, and review S1-14 against screens 33, 34, 41 (I did not compare it pixel by pixel).
**Plan for tomorrow:** Fix review findings on S1-13/S1-14, click-test week navigation and the error state, then start the S1-17 attendance API (model, endpoint, tests).
**Hours:** worked 4 of 4 planned
