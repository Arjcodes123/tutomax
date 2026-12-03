## Maneeha, Day 5 (Wed 2 Dec 2026)
**Done:**
- **Second-person run of Qurat ul Ain's S2-09 pages** (tutors and subjects, weekly schedule, enrollment list, enroll, transfer): table below.
- **S2-08, class link:** `app/frontend/src/admin/Invitations.tsx`, `inviteApi.ts`. When the role is Student, an optional "Add to a class" select appears (active classes that have not ended; fetched only when Student is chosen, so other roles never call the classes API). It sends `class_id`; the notice says "<name> joins <class> when the invitation is accepted."; list rows show "Will join <class> ..." from `class_name`; Resend keeps the wording. Server refusals are shown (422 under the field, 409 `class_inactive` as the page message). If the classes cannot be loaded the form still works and says so. 4 new tests in `invitations.test.tsx`. **Parent-to-child link not built** (PO cut).
- **S2-11, student page, first slice:** new `src/student/` (`api.ts`, `StudentHome.tsx`, `student-home.test.tsx`), `/home` now goes through `HomeRoute` (student sees the dashboard, parent still sees the Sprint 1 placeholder). Tiles: attendance %, next class, amount due, latest grade (only when sent); sections: upcoming classes, attendance history with Present/Absent as words, ended enrollments read-only with the screen 47 wording. Empty, 404 ("not available yet" + Try again) and error states. `App.tsx` (shared): one import and one element replaced. `test/auth-pages.test.tsx`: the student case moved out (it expected the placeholder).
- **The API shape is MY PROPOSAL**, not built by anyone: `GET /api/student/dashboard` -> `student{id,full_name}`, `attendance{present,absent,percent|null}`, `history[{date,class_name,status}]` (newest first, all enrollments incl. ended), `upcoming[{date,start,end,class_name,room|null}]` (not ended enrollments only), `amount_due{amount,currency,unpaid_invoices}`, `latest_grade{score,class_name,term_name}|null`, `enrollments[{id,class_name,subject,start_date,end_date|null,status}]`. Also FR-5.5: after an enrollment ends, no new sessions or charges after the end date. Not written into `docs/api-contract.md` (not my file).

**Tests/verification (real runs):**
- Frontend `npm test`, whole tree, last run: **254 passed, 13 files**; `npm run build` passes (`index-BYDqRl6f.js` 394 kB). tsc clean. (Earlier single-file runs also green; no 5 s timeouts this time.)
- **Live run 1, Qurat ul Ain's pages**, scratch database from `app.db.devdb reset`, own outbox, API 8852, Vite 5852, headless Chromium by my own script, outside hosts blocked, 360 px unless said: **95 of 96** checks plus one by reading the card text (the one "failure" was my own check string; the card plainly shows "Upcoming"). Earlier runs had script faults of mine (wrong column list, a class I had deactivated myself); fixed in the script, not the pages. Servers stopped.
- **Live run 2, S2-08 class link and the student page**, API 8862, a small forwarding proxy 8864 (all calls go to the real API; only `/api/student/dashboard` is answered from a fixed JSON when I switch it on), Vite 5862: **37 of 37**. Two earlier runs failed on my script (waiting for a select that was still loading; accepting before the resend finished; the sleep of the laptop killed the browser once). Servers stopped, ports free.

**Run of Qurat ul Ain's pages (what I did, step by step)**
| Page | Step | Result |
|---|---|---|
| Tutors and subjects | Opened from the "Tutors and subjects" link on the class list | Opens, title "Tutors and subjects", two Bright Minds tutors, not Northside's; no sideways scroll, nothing under 24 px (screenshot looked at) |
| | 21 subjects, then a 121-character one | Page messages "Enter at most 20 subjects." / "Each subject must be at most 120 characters."; nothing saved |
| | "Mathematics, physics ,, MATHEMATICS" | "Subjects saved."; database has Mathematics and physics (repeat merged, first spelling kept) |
| | Tab from the field to the button, Enter | Focus lands on "Save subjects of Sana Rahim"; Enter saves; reload keeps it |
| | Emptied the field, saved | Saved; database has none |
| | Deactivated the tutor in the database while the page was open, saved | "This tutor is no longer available. Reload the page."; nothing saved; after reload the tutor is not listed |
| | Tutor role opens the page | Access denied |
| Schedule | From "Schedule of Chem 2" on the class card | Opens, "Weekly Schedule - Chem 2", seed rows Tuesday and Wednesday 11:00 to 12:00 shown |
| | New empty row, Save | "Enter the start time." and "Enter the end time." |
| | End equal to start | "The end time must be after the start time." |
| | New Tuesday row 11:30 to 12:30 | "This overlaps session 1 on the same day." |
| | Back to back (12:00 to 13:00), Wednesday removed, with a marked future Wednesday session in the database | Saved; message with the counts including "kept"; the marked session still exists; unmarked future Wednesdays gone; Tuesday has 11:00 and 12:00 sessions; past sessions count unchanged |
| | Reload | Shows the two saved rows |
| | Pressed Add Session until the button stopped | 21 rows, button disabled; reload without saving shows 2 rows (nothing sent) |
| | Removed all rows, Save | "No weekly sessions yet." text, then saved; only the marked session is left in the future |
| | Deactivated class, ids 99999, abc, 0, 99999999999999, other academy's class | "is deactivated and its schedule can no longer be changed" with no form; each other one "Class not found", no data of the other academy |
| | Tutor role | Access denied |
| Enrollment list | Opened at 360 and 1280 px | 25 cards, equal to the API rows; Hira's ended Chem 2 enrollment shows Ended and has no Transfer; Fatima's later Math 101 enrollment shows Upcoming; no Northside rows; layout fine at both widths |
| Enroll form | Save with nothing | Three messages, focus on the Student select |
| | Start before the class began | Server text "Math 101 starts on 2026-11-02." under the date |
| | Start after class start | Mid-term note of screen 20 shown; end before start refused on the page |
| | Valid, then same student and class again | "Bilal Ahmed is enrolled in English 5." on the list; second save refused under the form ("already enrolled ... for some of these dates"), still on the form; Northside and deactivated classes not offered |
| Transfer | Opened from the card | Shows the current enrollment; the current class is not in the new class list |
| | Nothing chosen; date before enrollment start | "Choose the new class from the list.", "Enter the transfer date."; "The transfer date cannot be before the enrollment started." |
| | Marked an absence on 2 Dec, transfer date 1 Dec (the case Qurat ul Ain did not run) | Refused: "Attendance is recorded up to 2026-12-02. Choose that date or a later one."; nothing changed in the database |
| | Transfer date 2 Dec | "Fatima Zahra moved from Chem 2 to Urdu 4. The new enrollment starts on 3 Dec 2026."; old enrollment ended 2 Dec, new starts 3 Dec; list shows "Moved to another class." and "Moved here from another class.", old card has no Transfer |
| | The moved enrollment's transfer address again, 99999, abc, other academy's enrollment | "cannot be transferred" / "We could not find that enrollment." (each); no other academy data |
| | Student deactivated in the database while the page was open (the other case she did not run) | "This student's account is not active."; nothing changed |
| | Tutor role on list and form | Access denied; API 403 |
Result: **the five pages behave as contract 12.3 and 12.4 and screens 14, 15, 17 to 20 say; no defect that blocks.** Remarks, not blocking: (1) the attendance refusal prints the date as 2026-12-02 while the page elsewhere writes "2 Dec 2026"; (2) after that refusal the red message stays while the user fixes the date, until the next submit; (3) the enrollment list has no filter or paging (known). Not run: a real phone, a screen reader, a tutor or room booked twice (not checked by design), screen 21 (not built). My run is a second person for the pages; the enrollment API itself (`attendance_after_date`, inactive student) is also run through them now, which is what Abdul Rehman Javaid's S2-09 share needed.

**S2-08 class link run (real API, 360 px):** class field absent for a tutor, present for a student with exactly the four active Bright Minds classes plus "No class yet"; invite Sara into Math 101: notice names the class, list row says "Will join Math 101 ...", database invitation holds the class id; Resend keeps the wording; accepting the NEW link: 201 with `link_applied: true`, enrollment starts today; a student invited with no class: plain notice, no `link_applied` key; a class deactivated after the page loaded its list: refused with the server text on the page, form kept, nothing created; class deactivated between invite and accept: 201 with `link_applied: false`, no enrollment, account exists. Page layout fine at 360 px, no script errors, no traceback.
**S2-11 student page run:** with the real API (no endpoint): "Your dashboard is not available yet." with Try again (no broken page, 360 px fine); with the stub on and Try again: tiles, sections, ended wording, long class names wrap, no sideways scroll at 360 or 1280, nothing under 24 px; parent sees the placeholder; admin on `/home` and student on `/admin/users` get Access denied. **This proves only the page against my own proposal.**

**Problems hit:** the laptop slept mid-run and killed the browser; reran. A heredoc with quotes failed in the shell twice; I used the editor. No other product problem.
**Not done / what will not fit (plain words):**
- **S2-11 is not Done and cannot be this sprint without the PO's API** (she expects no room). Page 1 slice only: no grades list, no parent, no fee list (screens 45, 48 to 51 are not mine today). If the API appears on Day 6 or 7 I wire it and run it; otherwise the story ends as "page built, API missing".
- Cut by the PO and now zero in my state file: S2-13, S2-17, S2-18 (my 3), S2-21, S2-22, my S2-19 pages. S2-24 (5) has had no time since Day 3; I expect only a part (keyboard and 360 px checks I already do in every run, no Playwright suite, no real phone). S2-26 my paperwork 1: not started.
- Nothing of the parent-child link, as decided.
**Blocked on:** Qurat ul Ain's student dashboard API for S2-11 (not started).
**Asks (for teammates):**
- Qurat ul Ain: (1) please run the new `/admin/users` (class field). (2) Can your S2-11 API match, or tell me your shape; mine is above. Without it S2-11 stays In Progress. (3) The two remarks above on the transfer page, if you want them fixed (they are in your file).
- Javeria: should the student be told when `link_applied` is false? Today nobody sees it.
- Abdul Rehman Javaid: the API proposal above could go into contract section 15 or a new section; I did not touch the contract.
**Plan for tomorrow:** fix what your runs find; S2-11 wiring only if the API exists; S2-24 keyboard and 360 px pass on the pages I own (login, signup, invitations, join requests, student home); S2-26 my paragraph.
**Hours:** worked about 4 of 4 planned
