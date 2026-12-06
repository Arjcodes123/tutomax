# Sprint 2: Product Owner acceptance pass 5 (Day 8, Sat 5 Dec 2026, final), by Qurat ul Ain

Update to pass 4. Same rule: accepted only with a second person's written run. New runs since pass 4: Abdul Rehman Javaid on my S2-18 and S2-09 (his worklog, round 2: 54 API checks, browser at 1280, 768, 360 px); Maneeha on my grade, student detail and link-parent pages and her own keyboard walk (review spec, three sizes), the demo path 3 of 3 and conformance 204 of 204; Javeria on the audit and platform pages and the lockout (live burst 5 x 401, 25 x 429).

## Decision as Product Owner: deactivated students on the attendance sheet
Rule: **a student whose account is switched off is not on the attendance sheet, unless a mark for that session was already saved; then the row stays** (history is never hidden and a saved sheet can still be corrected). The tutor cannot save a mark for a hidden student. Built in `app/teacher_api.py` (`_active_roster`, one place for the sheet and the save), test `test_deactivated_student_is_off_the_sheet_unless_already_marked` in `tests/test_attendance.py`; 82 passed over attendance, tutor API, two windows and teacher grades. The grade date defect ("NaN Dec 2026") is already fixed with `slice(0, 10)`; `grades.test.tsx` 12 of 12.

## Verdicts
| Story | Pts | Verdict | Basis, and what is not covered |
|---|---|---|---|
| S2-18 grades | 11 | **Accepted in reduced scope** | Abdul Rehman Javaid's run: terms 11 of 11, tutor entry 16 of 16 (range 0 to 100 with two decimals, one bad row saves nothing, no PUT sent from the page), history 3 rows with replaced values kept, no leak between tutors, student list; browser at three widths; Maneeha's layout and axe run. The parent sees the current grade (his S2-17 run). **Not covered:** grade trends report (screen 29) |
| S2-09 classes and enrollment | 15 | **Accepted in reduced scope** | Pass 1 accepted everything inside one academy on Maneeha's and Abdul Rehman Javaid's runs. The open part was moving a student to another academy; it is decided (contract 12.5): leave, then a new invitation to another email. His run of leave and student detail: 21 of 21 (leave date limits, second leave 409, account off, history kept, amounts equal the student's own numbers), browser at three widths. **Not covered:** a screen to switch an account on again, an automatic link between old and new account; his own share still lists 3 points open |
| S2-23 hardening | 7 | **Not accepted** | Second-person runs exist for the lockout burst (Javeria, 30 guesses: 5 checked) and time zone use is built, but two-window attendance, the command time zones and the persistent per-IP limits have only their authors' runs, and the "no live code" counter is still in memory. The roster rule is decided and built today with my own test only |
| S2-24 quality | 8 | **Not accepted** | Playwright demo path 3 of 3 by a second person (my run). The keyboard walk and the conformance run (204 of 204) are by their author only, and the real phone check is the owner's |
| S2-25 deployment readiness | 5 | **Not accepted** | Built and read, `dev.cmd -Empty` run by Javeria (1 user, head 0011, admin login); never deployed, no Docker, no HTTPS host, the hidden password prompt was never typed at a console |
| S2-26 submission | 6 | **Not accepted** | Markdown sources exist (manual, backlog, test cases and results, review); the Word files of the Sprint 2 documents are not made |
| S2-16 PostgreSQL | 8 | **Not accepted: needs a real PostgreSQL server (the owner's)** | SQL is generated and compared offline (31 tests); no server has ever accepted it, upgrade and downgrade and the suite have not run there |
| S2-20 Brevo email | 5 | **Not accepted: needs a real Brevo key and a verified sender (the owner's)** | Everything up to the call is built and tested against a mock; no real message was sent |
| All others | | Accepted as in passes 1 to 4 | S2-13, 17, 21, 22 as written in pass 4 |

## Totals (computed by script from `sprint/sprint2/backlog.json`)
Accepted **20 stories, 149 of 188** points. Not accepted 6 stories, **39** points: S2-16 8, S2-20 5, S2-23 7, S2-24 8, S2-25 5, S2-26 6. 149 + 39 = 188. "Reduced scope" is named in each row.
