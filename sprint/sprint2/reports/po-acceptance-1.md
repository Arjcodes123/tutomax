# Sprint 2: Product Owner acceptance pass 1 (Day 6, Thu 3 Dec 2026), by Qurat ul Ain

Checked against `sprint/planning/sprint2/acceptance-criteria.md`, with the Day 5 cuts and reductions applied. Rule: a story is accepted only when a second person has run it and written down what they ran. "Wn" means that person's Sprint 2 worklog of Day n. My own runs of my own work do not count. State files belong to their owners: where I accept, the owner may set Done.

## Accepted (11 stories, 68 of 188 points)
| Story | Pts | Written second-person run | Conditions and what the run did not cover |
|---|---|---|---|
| S2-01 close-out | 2 | Javeria W1: README on a clean copy. Swagger dry run recorded in ARJ W1 | Same laptop with caches, not a new machine. Her five README findings were fixed by ARJ (W2); the fixed README has not been followed again. Both owners may set Done |
| S2-02 client fixes, 360 px | 3 | Mine W3 (46 of 46) | Accepted Day 3, unchanged. No real phone, screen reader or keyboard walk |
| S2-03 CR-01 paperwork | 3 | Javeria W2 | Done Day 3, unchanged |
| S2-04 Platform Admin | 8 | Javeria W2, from an empty database | Accepted Day 3, unchanged |
| S2-05 tutor sign-up API | 8 | Mine W2 (83 of 84, the failure was my script). Decision 6 (added Day 3): mine today, through the page, 3 of 3 | Accepted Day 2. Real email never sent |
| S2-06 sign-up and waiting pages | 5 | Mine W2 | Accepted Day 2, unchanged |
| S2-07 join requests | 5 | Maneeha W3 (API), mine W4 (page, 19 of 19) | Accepted Day 4. Javeria may set her point Done |
| S2-08 invitations, student-to-class link | 8 | List and resend page: mine W5. Class field on the page: **mine today, 13 of 13**. Link API: ARJ W6, Maneeha W5 | Reduced scope: no parent-to-child page (cut). The child link API exists and was run by ARJ. Remark F4. Javeria and Maneeha may set Done |
| S2-10 admin shell and dashboard | 3 | Maneeha W2 | Done Day 2, unchanged |
| S2-14 fees and invoice generation | 11 | ARJ W5 (61 of 61 with real rows) and W4 (fee API); Javeria W3 (tables and money) | Both criteria met: a second run creates no duplicate, tax is on the invoice total. "Scheduled" means the command run daily by hand or by a host; there is no scheduler. Fee and invoice pages (my unpointed work): screens 22 to 24 accepted on Maneeha's run (W6); screen 25 not yet (see the late update) |
| S2-15 test payments (reduced: FakeGateway only) | 12 | API: ARJ W6 (live, forged and wrong-amount webhooks). Pages 48 to 51: Javeria W6 (36 of 36). Her two payment fixes of today and migration 0007: **mine today, 10 of 10** | All three criteria met. Accepted late in the day (see the late update). No real gateway, no receipt email. A student and a parent paying in the same instant can both succeed (recorded, refund by hand). PostgreSQL never run. Javeria may set Done |

## Not accepted (8 stories, 80 points)
| Story | Pts | Verdict and reason | What is good already |
|---|---|---|---|
| S2-09 classes, schedule, enrollment | 15 | **Rejected as a whole:** FR-2.8 transfer to another academy is design only (waits for lecturer question 5) | Everything inside one academy is accepted: Maneeha W4 and W5 (classes, subjects, schedule, enrollment, transfer, 95 of 96 plus one read by eye), ARJ W4 (APIs). I also checked today that a transfer keeps the old attendance and deactivating a class keeps history. My share has nothing left; screen 21 and filters were cut |
| S2-11 student dashboard | 8 | **Rejected:** there is no student API. Maneeha's page has only met her own proposed shape | Admin revenue tile equals the report (ARJ W6, and my run today) |
| S2-12 reports | 13 | **Not yet:** API accepted with finding F1 (run below). Pages built today, nobody else has run them | Attendance and revenue numbers equal my own computation; empty range and refusals behave |
| S2-16 PostgreSQL | 8 | **Rejected, Blocked:** PostgreSQL has never run | SQLite migrations checked |
| S2-18 grades | 11 | **Rejected:** no tutor grade pages, terms page or admin history page; the tutor API was built today and has no second-person run | Terms API and admin history API now have one (mine today, below) |
| S2-19 notifications | 13 | **Not yet:** the manual fee reminder was run under S2-14. Javeria's attendance alert and automatic reminder are today's work with no second-person run | |
| S2-20 real email | 5 | **Rejected, Blocked:** no real email has ever been received | Failure handling run by Maneeha W3 |
| S2-23 hardening | 7 | **Rejected:** ARJ's login lockout and Javeria's forgot-password timing (today) are written, neither has a second-person run; the rest is open | |

Not up for review: S2-24 (8) and S2-26 (6). Cut on Day 5, not delivered: S2-13, S2-17, S2-21, S2-22, S2-25 (26). Sum: 68 + 80 + 14 + 26 = 188.

## Late update (same day, after Maneeha's Day 6 worklog and Javeria's standup appeared)
- Javeria and Maneeha worked in parallel with this pass. My runs used the working tree as it stood at the time; `app/payments` and notification files changed during the day.
- **Screens 48 to 51:** my morning standup said they would not be built. They were built, and **I now keep them in scope**: the Day 5 cut removed only the real sandbox. Javeria's written run of them (W6, 36 of 36) arrived afterwards. She also changed `app/payments` after ARJ's run, so I ran those fixes as second person: scratch database at head 0007, own outbox, uvicorn 8076, **10 of 10** (3 setup and 2 log checks included): six double starts at the same instant each gave 201 and 200 with one attempt; a linked parent (link written by SQL) gets an attempt of their own and pays; the student's open attempt then answers 409 `invoice_paid`; one success. **S2-15 is accepted.**
- **PO answers to Javeria on S2-19:** 3 days for due soon, absence alerts 7 days back, parents mailed, a failed message not resent, alerts by command: all accepted for the reduced scope. S2-19 still needs a second-person run.
- **Fee pages:** Maneeha's written run (W6) passes screens 22 to 24 and found screen 25 listing only a count of payment attempts. I fixed it (`Invoices.tsx`, one new test; my own live check on real attempts, 9 of 9 including setup and log checks). Screen 25 needs her re-check.
- **S2-11:** my yes to Abdul Rehman Javaid building the API stands.

## Sprint-level criteria (the demo from an empty database)
| # | Criterion | Today |
|---|---|---|
| 1 to 4 | Platform Admin, first admin, tutor sign-up, approval | Met in earlier runs (ARJ's chain W4 by API; pages run per story) |
| 5 | Class, tutor, schedule, invite and enroll a student | Pages exist and were run one by one; not yet as one browser walk from empty |
| 6 | Student sees attendance and upcoming classes | **Not met** (no student API) |
| 7 | Attendance report with CSV download | Works in my own browser run today; needs a second person |
| 8 | Installable PWA | **Not met, cut** |
| 9 | All tests and build pass, README | Frontend 281 passed and build passes (my last run today). I did not run the whole backend suite |

## Second-person runs I did today
Setup: scratch database (`alembic upgrade head`, `alembic check` clean, seed), own outbox, uvicorn 8076, Vite 5276, headless Chromium driven by my own script, outside hosts blocked. Today = 2026-12-03. Servers stopped, ports free. Script `qurat/live_d6.py` in the session scratchpad.

**Reports API, S2-12, Abdul Rehman Javaid (contract 17): last run 57 of 57** (includes 3 setup checks, 2 log checks and 3 PO checks on S2-09). Marks entered through the tutor API, one session then cancelled and one future mark written by SQL; fees through the API, real generation, issue and paid dates moved by SQL. Attendance for two months, a quarter, a two-day range, one class and one student equals my own computation from the raw rows. Revenue for two months, the quarter, one class and one student equals my own computation; December `collected` equals the dashboard. CSV: attachment name, columns, numbers equal to the JSON, formula-like name quoted. Refusals: 422 on the right field (7 cases), 366 days accepted, extreme dates no crash, other academy and wrong ids 404, tutor, student and parent 403, no session 401. I also opened both CSV files in the Excel on this laptop: columns correct, finding F1. Earlier runs stopped or failed on my script only (wrong column name, my hand-made future mark blocking my transfer, a wrong class and a wrong order in my PO check).

**Class field on `/admin/users`, S2-08, Maneeha, 360 px: 13 of 13.** Field only for Student; list equals the active classes; invite, notice, list row, database row; Resend keeps the wording; new link accepts with `link_applied: true`, enrollment from today; class deactivated while the page was open: refused with the server text, nothing created; then without a class; tutor denied.

**Forgot password for an unfinished sign-up, S2-05, Javeria: 3 of 3.** Same "emailed" screen, no reset link, "Finish your Tutomax sign-up" mail without the academy name.

**Terms API and admin grade history, S2-18, Abdul Rehman Javaid:** terms 8 of 8 (create, same name, one-day overlap, bad input, roles, academy scope). History, on rows written through my new tutor API: both rows newest first with the older value and the recorder, refusals 422, 404, 403, 401, deactivated student readable. Finding F2.

## Findings
| # | For | Finding |
|---|---|---|
| F1 | ARJ, S2-12, **fix before I accept** | The CSV is UTF-8 without a byte order mark. Excel shows an accented or Urdu name as garbled characters. Starting the file with the mark (`utf-8-sig`) should fix it; please add a test |
| F2 | ARJ, S2-18 | `recorded_at` in the grade history has no time zone (`2026-12-03T11:44:26`, local time about 16:44), so a browser would read it as local time. The tutor grade view sends it with `Z` (`app.invites.security.iso`) |
| F3 | ARJ, S2-12, minor | A class or student report does not say which class or student, in the JSON or in the CSV's first row |
| F4 | Maneeha, S2-08, minor | After "This class is deactivated" the class list still offers that class until a reload |

## What will not be delivered (to be said at the Review)
Student dashboard unless its API lands and is run; tutor grade pages, terms page and admin grade history page; the attendance alert unless its run is written; PostgreSQL; real email; a real payment sandbox; report charts, PDF and grade report; the five cut stories.
