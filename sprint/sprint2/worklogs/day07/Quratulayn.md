## Qurat ul Ain, Day 7 (Fri 4 Dec 2026), integration day
**Done:**
- **S2-11, student dashboard API** (taken over from the offer to Abdul Rehman Javaid): new `app/backend/app/student/` (`router.py`, `service.py`), one block in `app/main.py`, new `tests/test_student_dashboard.py`, contract v0.16 **section 19**. `GET /api/student/dashboard`, student only, in Maneeha's proposed shape plus `history[].term_name`. No table, no migration. Standup and contract shape were written before the code.
- **F1 fixed** (`app/reports/service.py`, his file, only this): the CSV starts with the UTF-8 byte order mark. One new test in `tests/test_reports.py` (accented and Urdu name); two old assertions there now decode `utf-8-sig`; one sentence in contract 17.
- **Second-person run of Javeria's S2-19 notifications:** all its checks pass. Details and remark R1 in `reports/po-acceptance-2.md`.
- **PO acceptance pass 2:** `reports/po-acceptance-2.md`. S2-19 accepted in the reduced scope (retry and admin view still missing, said there): 12 stories, 81 of 188. S2-11 and S2-12 wait for Maneeha's written runs. S2-23 rejected.
- State file updated (S2-11 In Review, 1 left; S2-12 In Review, 1 left).

**Tests/verification (real runs):**
- `test_reports.py`, `test_student_dashboard.py`, `test_notifications.py`: **36 passed**; the first two again at the end: **16 passed**. `test_teacher_grades.py`, `test_health.py`: **34 passed**. I did not run the whole backend suite, and no frontend tests or build (I changed no frontend file).
- **Fresh-database run, my part** (empty file, `alembic upgrade head` to 0007, `alembic check` clean, no seed, own outbox, uvicorn 8077, Vite 5277, headless Chromium at 360 px, outside hosts blocked; script `qurat/live_d7.py` in the session scratchpad): **48 of 48** (first run 47 of 48: wrong expectation in my script). It holds the S2-19 second-person checks and, as **my own work, not a second-person run**: history and counts equal my own query of the raw rows, amount due equals the Fees list, upcoming, latest grade from a tutor save, parent and tutor 403, `/home` on the real API with tiles and layout (screenshot looked at; Maneeha's term headings of today were already showing), no script errors, no traceback. Ports free afterwards.
- **CSV in the Excel on this laptop:** the files from that run open with correct columns; the accented name and the Urdu name read back with the right characters.
- Past and cancelled sessions, one deactivated parent and a temporary student deactivation were written by SQL (there is no page or API for them).

**Answers to Abdul Rehman Javaid (launch checklist):** read. Daily generation and "FakeGateway not for real users" are as I decided. To change: head is 0007; `python -m app.notifications.send` must be scheduled (hourly) beside generation; "the reminder has no history" is outdated (status is stored, still no retry or admin view); add that `--date` really sends and uses up reminders; add that only a student's class can be linked on the invite page, linking a parent to a child has no page; add the lockout burst defect (below) to the known limits. I did not edit the file.

**Answers to Javeria:** (1) S2-19 run done, accepted reduced, you may set your share Done. (2) Lockout defect: not fixed today, said at the Review as a known defect, must be fixed before a real launch; S2-23 is not accepted. (3) I did not run your two timing changes.

**Problems hit:** a shell edit turned my escape sequences into real invisible characters in the CSV code and test; found by the test collection error and replaced with escapes. My live script needed two small fixes of its own. The live run is slow on this laptop and had to go to the background.
**Not done / what will not fit (plain words):**
- **S2-11 is not Done:** needs Maneeha's written run. No student grades list (`/api/student/grades`), no term selector, no parent dashboard.
- **S2-12 is not Done:** report pages need her written run; no charts, PDF or grades report.
- **S2-18:** tutor grade pages (38 to 40), terms page and admin history page not started; no time left. Grades and terms can be entered only through the API. To be said as not delivered.
- S2-24 and S2-26 not started: no User Manual text yet for fees, reminders, reports, grades or the student page.
- F2 (grade history time without zone) and F3 (report does not name its class or student) are still open.
**Blocked on:** None
**Asks (for teammates):**
- Maneeha: write your run of `/home` against contract 19 and of the report pages; those two decide S2-11 and S2-12. Restart your API if it was started before today's `app/student`.
- Javeria: remark R1 on `--date`, in the contract or the checklist note.
- Abdul Rehman Javaid (Day 8): the checklist points above, Javeria's README findings, and the burst defect in the lockout; look at the three changed lines of mine in `app/reports` and `test_reports.py`.
**Plan for tomorrow (Day 8):** acceptance update from Maneeha's worklog, Review demo, S2-26 (User Manual, test records) and the Retrospective.
**Hours:** worked about 4 of 4 planned
