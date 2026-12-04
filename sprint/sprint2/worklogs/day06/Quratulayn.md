## Qurat ul Ain, Day 6 (Thu 3 Dec 2026)
**Done:**
- **PO acceptance pass 1:** `sprint/sprint2/reports/po-acceptance-1.md`. Accepted 11 stories, 68 of 188 points: S2-01, 02, 03, 04, 05, 06, 07, 08, 10, 14, 15 (S2-15 late in the day, FakeGateway only). Not accepted: S2-09, 11, 12, 16, 18, 19, 20, 23 (80 points), with reasons and four findings.
- **Second-person runs** (details in that report): reports API (ARJ, 57 of 57 in the last run), `/admin/users` class field (Maneeha, 13 of 13), forgot password for an unfinished sign-up (Javeria, 3 of 3), terms API (ARJ, 8 of 8) and admin grade history on rows from my write API. Later: Javeria's two payment fixes and migration 0007 (10 of 10, setup and log checks included).
- **S2-18, tutor grade API (contract 15.3) and tutor history (15.4):** new `app/backend/app/teacher_grades.py` (`GET /api/tutor/classes`, `GET` and `PUT /api/tutor/classes/{id}/grades`, `GET /api/tutor/students/{id}/grades`), one block in `main.py`, new `tests/test_teacher_grades.py`. Append only, all or nothing, no model change, no migration.
- **S2-12 report pages:** `src/admin/Reports.tsx`, `reportsApi.ts`, `reports.test.tsx`, routes in `AdminPortal.tsx`, one filter in `admin.test.tsx`. Screens 27, 28, 30 (no charts) and 31, with CSV export. Grades is not offered.
- **Screen 25 fix (Maneeha's finding):** `src/admin/Invoices.tsx` and `feesApi.ts` now list every payment attempt; one test in `fees.test.tsx`. PO decision, corrected during the day: screens 48 to 51 stay in scope.
- Contract v0.15 (15.3, 15.4, a note in 17, changelog). State file updated.

**Tests/verification (real runs):**
- `tests/test_teacher_grades.py`: **33 passed**. `test_teacher_api.py`, `test_grade_history.py`, `test_reports.py`: **43 passed**. I did not run the whole backend suite.
- Frontend `npm test`, last run after the screen 25 fix: **281 passed (15 files)**, `npm run build` passes. An earlier run today had 1 failure in Maneeha's `auth-pages.test.tsx`, caused by me (it expects a heading "Reports"); I changed my heading, not her test.
- Live check of **my own** work (not a second-person run): scratch database, uvicorn 8076, Vite 5276, headless Chromium by my own script: **34 of 34**, including setup, log checks and the admin history checks. Grade save, update, a score of 101 with nothing saved, other tutor 403; report pages against the API reply, CSV download saved and byte-equal to the API file, empty month, errors, tutor denied, 360 px on four screens (I looked at the attendance screenshot). The heading change came after this run; only the unit tests and build cover it.

- Live check of the screen 25 fix (own work), two real attempts through the fake gateway, 360 px: **9 of 9** including setup and log checks.

**Problems hit:** my live script had its own mistakes (ports copied from yesterday, a column that does not exist, a wrong class and order in one check); fixed in the script and rerun. Two edit scripts for the contract failed on my quoting before changing anything; the third worked.
**Not done / what will not fit (plain words):**
- **S2-18 is In Progress, 3 of my 5 left:** no tutor grade pages (38 to 40), no terms page, no admin history page. A tutor can enter grades only through the API, and a real academy can create terms only through the API. I do not expect all of these before the Review.
- **S2-12 is In Review, not Done:** my pages need a second person; the charts of screens 28 and 30 are not built; F1 is open.
- **S2-11 (my 4):** nothing built by me; the API is handed to ARJ.
- S2-09: my share set to Done on Maneeha's runs (the last point was screen 21 and filters, cut on Day 5). The story is not accepted (cross-academy transfer).
- S2-24 (3) and S2-26 (3) not started. The User Manual has nothing yet on fees, reports or grades.
- My share burned 10 points today. From 73 that is 63 before anybody else's Day 6 is counted, against an ideal of 47.
**Blocked on:** None
**Asks (for teammates):**
- ARJ: (1) fix F1 (CSV in Excel), please look at F2 and F3; (2) build the student dashboard API (yes in my standup); (3) run my tutor grade API (15.3, tutor history) as second person.
- Maneeha: run my report pages `/admin/reports` and re-check screen 25. F4 is yours. Set S2-08 as you see fit.
- Javeria: S2-15 accepted, you may set it Done. Your S2-19 defaults and alerts by command are accepted; User Manual line on the automatic reminders goes into my S2-26.
- ARJ: (4) please run Javeria's S2-19 as second person, as she asked.
**Plan for tomorrow:** the fresh-database run (my part: classes to reports in the browser), fixes from the runs, terms page if there is room, S2-26 paperwork.
**Hours:** worked about 4 of 4 planned
