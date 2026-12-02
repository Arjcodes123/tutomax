## Maneeha, Day 4 (Tue 1 Dec 2026, mid-sprint check-in)
**Done:**
- **Fixes from the S2-07 run:** nothing in the page needed fixing; my Day 3 run found only the "reject answers 204, so no failed-email message" limit, which is as the contract says. `mocks/mock-api.mjs` still not updated.
- **New finding while running Qurat ul Ain's pages, in my own area (S2-02 auth):** with the API down, reloading any signed-in page showed the plain login screen, as if the user had been signed out. Fixed: `AuthContext.tsx` keeps a `loadError` when the first session check gets no answer or a 5xx (not a 401), and `ProtectedRoute.tsx` shows that message with "Try again" instead of redirecting. A 401 still goes to login or screen 07 as before. New test in `src/test/auth-pages.test.tsx` (503 on /me, no login page, Try again recovers).
- **S2-08, my part, page `/admin/users` (Users & Invitations):** `src/admin/Invitations.tsx`, `inviteApi.ts`, route added in `AdminPortal.tsx` (one import, one Route, 'users' in the not-built filter), one filter in `admin.test.tsx`, new `invitations.test.tsx` (8 tests). Invite form (name, email, role tutor, student or parent) on 3.1; list of unused invitations (name, role, email, sent date, valid until or "Expired on"), newest first, with Resend per row, on 12.2 (Javeria published `GET /api/invitations` and `POST /api/invitations/{id}/resend` during the day; keys are the outline's). `email_sent: false` is said (created, email not sent, use Resend); the taken-address text is the server's own. Long names and addresses wrap.
- **Not built in S2-08:** linking a student to a class and a parent to a child (needs `class_id` and `child_user_id` on 3.1, Javeria said not today; no parent-child table yet). The form has no such fields, so nothing is invented.

**Tests/verification (real runs):**
- `npm test` on the final tree: **225 passed, 11 files**, first time green (I ran it twice earlier today: one run had 2 failures in Qurat ul Ain's new `schedule-enrollment.test.tsx` while she was still editing, the next run had none). `npm run build` passes (`index-Bbr80RSF.js` 369.82 kB).
- Live runs, headless Chromium driven by my own script (not the Chrome tools), outside hosts blocked, own scratch database from `alembic upgrade head` plus seed, own outbox, API 8752/8762 (and 8763 with Brevo and no key so every email fails), Vite 5752/5762/5763, per-IP limits off. Servers stopped; nothing is listening on those ports.
  - Classes pages: **61 of 62**. The one failure is my script expecting the text "reach the server" while the real page said "Something went wrong on our side. Please try again in a moment." with Try again (the Vite proxy answers 5xx when the API is down); the behaviour it checks (no login page, Try again present) was right. An earlier run had also failed on my own script (a typed end date before the start date, a database update that was never committed, upper case role names); these are script faults, not page faults.
  - Users and Invitations page against Javeria's real API: **43 of 43** (first run 42 of 43: very long name plus address made the green notice 570 px wide at 360 px; fixed with a wrapping rule, rerun passed).

**S2-09: my second-person run of Qurat ul Ain's classes pages (screens 12, 13, 16)**
Seed data, signed in as the Bright Minds admin, 360 px unless stated.
| Step | What I did | What I found |
|---|---|---|
| List | Opened Classes | Four seed classes as cards with the Active word, subject (code, room), tutor, weekly schedule, students today; the other academy's Biology class not shown; tab title "Classes"; no sideways scroll or control under 24 px at 360 and at 1280 (looked at screenshots of both) |
| Add, empty | Pressed Save Class with nothing | All five messages (name, subject, code, start date, tutor); focus on the first field; no request sent (still 4 classes) |
| Add, end before start | Start 14 Dec, end 1 Dec | Message on the page, no request, nothing created |
| Add, taken code | Code `math-101` (other capitals) | Server text "Another class in your academy already uses this code." on the code field and as the page message; nothing created |
| Add, valid | Name, subject, code BIO-1, room, start date, tutor | Back on the list with "Test Class One was saved."; server row has start 14 Dec, no end date, room, 0 students, "No weekly schedule yet" |
| Edit | Opened Edit, changed name and end date | Fields pre-filled, tutor pre-selected; saved with notice; server shows the new name and end date; room kept |
| Edit, date before existing sessions | Math 101 with the end date one day after its start | Refused: "Please check the highlighted fields." and on the date field "This class already has an enrollment or a session on 2026-12-07."; nothing changed |
| Edit, tutor gone meanwhile | Chose a tutor, deactivated that account in the database, saved | "That tutor or class is no longer available. Reload the page and try again."; after reactivating, the same save worked and the server shows the new tutor |
| Keyboard | Tab through the list to Edit Math 101, Enter | The edit form opens |
| Deactivate | Deactivate, read the question, Cancel, then confirm | Question names the class and says history is kept; Cancel changed nothing; confirm gives "Test Class Renamed is deactivated.", Inactive word, no Edit or Deactivate left; server inactive; its edit page says it is deactivated and shows no form; deactivating again by API is 200 |
| Deactivate twice | Opened the question, deactivated the same class by API, then confirmed on the page | Page ends Inactive with the notice, no error |
| Wrong ids | Edit with 99999, abc, 0, 99999999999999 and the other academy's class id | Each "Class not found" with a link back; no data of the other academy shown |
| Roles | Tutor opened add page and list; signed-out visitor | "Access denied"; login screen |
| No tutor | All tutors switched off, opened Add Class | Explains that a class needs a tutor and links to Join Requests; no form |
| Long values | Class with a 95-character name, long subject, 30-character code, long room; edit form; typed 150 characters into the name | No sideways scroll at 360, nothing under 24 px; name stops at 120 characters |
| API stopped | Stopped the API, reloaded the class list, started it, Try again | This showed the login-screen bug above; after my fix: message with Try again, and Try again loaded the list |
| Logs | Read the API logs, collected page script errors | No traceback, no script errors |

Result: **classes add, edit and deactivate behave as screens 12, 13, 16 and contract 12.3 say; no defect in Qurat ul Ain's pages.** Remarks, not blocking: after a failed Save the "Please check the highlighted fields." text is shown above the field text (fine); the Role/tutor select keeps its last value after a save (my page, not hers). Not covered: real phone, screen reader, her Schedule and "Tutors and subjects" pages, enrollment pages (she added them during the day, I did not run them), PostgreSQL. I ran with seed data; the "no seed data" chain is not what I ran.

**Not done / what will not fit (plain words):**
- S2-07 is still **In Review**: Qurat ul Ain said in her standup she runs my page today.
- S2-08 is **In Progress, 3 of 5 points left**: the class and child links (needs Javeria's `class_id` and `child_user_id`, and a parent-child table that does not exist), and a second-person run of my page.
- S2-11, S2-17 (needs S2-11 and S2-08 links), S2-18 (grades, nobody has room), S2-13, S2-24, S2-21, S2-22, S2-19, S2-26: not started. S2-13 and S2-24 groundwork: none, the run took the time. 20 points of my own (S2-11 3, S2-17 5, S2-18 3, S2-13 4, S2-24 5 is 20) are still in front of Days 5 to 7, plus S2-19, S2-21 and S2-22 on top; with Qurat ul Ain's and Javeria's own overload I think S2-17 and S2-18 do not fit unless something else is cut.
- Test runs of the whole frontend take about 45 s alone and fail with 5 s timeouts when another run is going at the same time; I have not raised the timeout yet.

**Problems hit:** two long shell heredocs failed on quoting so I wrote the scripts with the editor; my first class run had four wrong expectations of my own (above).
**Blocked on:** None
**Asks (for teammates):**
- Qurat ul Ain: classes run above, nothing to fix in screens 12, 13, 16. Please run my S2-07 page and S2-08 page; your Schedule, subjects and enrollment pages are still unrun by a second person.
- Javeria: your list and resend work with my page (43 of 43 live). Please write `class_id` and `child_user_id` on 3.1 when you have room; the page has no fields for them until then. Resend answering 409 for a used invitation is shown with your own text.
- Abdul Rehman Javaid: you asked for my run of the classes pages; it is the table above. Contract 12.2: list and resend are built, page built, in review.
**Plan for tomorrow:** S2-08 class and child links if Javeria's fields exist; second-person runs I am asked for (Qurat ul Ain's schedule and enrollment pages); then S2-11 student dashboard or S2-18 groundwork as the plan says.
**Hours:** worked 4 of 4 planned
