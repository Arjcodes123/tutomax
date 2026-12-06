## Maneeha, Day 7 (Fri 4 Dec 2026), integration day
**Done:**
- **The demo as one browser walk from an empty database** (steps and breaks below). The chain from Platform Admin to CSV report works in the browser.
- **S2-11:** `/home` is wired to Qurat ul Ain's `GET /api/student/dashboard` (contract 19). `src/student/StudentHome.tsx`, `api.ts`: history grouped under term headings when the API names a term; the "Next class" tile skips a session of today that is already over; the "not available yet" special case is gone.
- **Parent home** (`src/pages/ComingSoon.tsx`): it still said "Coming in Sprint 2". It now says the parent dashboard is not built and links to Fees.
- **F4** (`src/admin/Invitations.tsx`, my S2-08 code, assigned to me by the PO): after the server refuses the chosen class, the list is fetched again and the choice is dropped.
- Tests: `student-home.test.tsx` (term headings, next class; the 404 case rewritten; the clock is fixed so the day does not matter), `invitations.test.tsx` (F4), `auth-pages.test.tsx` (new parent wording).
- **Second-person runs of Qurat ul Ain's S2-11 API and S2-12 report pages, and screen 25 re-checked:** all pass (below).
- **S2-24 slice:** axe-core in a real browser at 360 px (WCAG 2.x A and AA, colour contrast included) on 31 page states of the walk and of the run: **no violations**. No keyboard walk of every page, no Playwright suite in the repository, no real phone.
- State file: S2-08 Done (PO's run 13 of 13 and acceptance pass 1; the F4 change came after her run and is run only by me). S2-11 In Review, 1 left. S2-24 3 left.

**Tests/verification (real runs):**
- Frontend `npm test`, whole tree, after my last change: **284 passed (15 files)**. `npm run build` passes (417.60 kB JS). I changed no backend file and ran no backend tests.
- All live runs: private SQLite file and outbox, API 8882, Vite 5882, headless Chromium by my own scripts (`maneeha/d7/` in the session scratchpad), outside hosts blocked, 360 px unless said, per-IP limits on, server date 4 Dec 2026, no demo mode. Excel check on the Excel of this laptop. Servers stopped, ports free.
- Walk, last run: part 1 **56 of 57** (the one failure is my layout rule counting the radio buttons that are hidden inside the Present/Absent labels; the added check that the labels are at least 24 px high passes), part 2 **58 of 58**.
- Second-person run: **106 of 106** (setup and log checks included).
- Demo start through `scripts/dev.ps1` with the frontend (Javeria's steps, ports 8883/5883): **4 of 4**, nothing was seeded.
- No browser script error and no API traceback in the walk and the second-person run.

**The walk from empty (database from `alembic upgrade head`, only command before it: `create_admin`)**
| Step | What I did in the browser | Result |
|---|---|---|
| 1 Platform Admin | Sign in, empty list, onboard academy; code on the page equals the database | Works |
| 2 First admin | Invite link from the outbox, password, code, empty dashboard (screen 10), academy code on Join Requests | Works |
| 3 Tutor sign-up | From the login link, code typed in small letters with spaces, OTP, Waiting for approval without academy name, tutor page refused | Works |
| 4 Approval | Dashboard shows 1 waiting, Approve, tutor lands on an empty My Schedule | Works |
| 5 Class, tutor, schedule | First class with tutor, two weekly sessions (one today); invite a student into the class, a second without; invite a parent; enroll the second student by the form | Works |
| 6 Attendance, student | Tutor marks one present, one absent; each student sees own percent, history, upcoming classes (accented and Urdu names) | **Broke at the start of the day (no API); works now.** "Next class" showed the finished 09:00 session: fixed |
| 7 Fee and payment | Fee, `python -m app.billing.generate` in a terminal, amount due on `/home`, declined card, 4242, "Nothing to pay"; parent home to Fees | Works. Parent home wording fixed |
| 8 Admin | Revenue tile equals the payment; screen 25; reminder mail; `python -m app.notifications.send` | Works |
| 9 Reports | Attendance and revenue for the month, Export CSV saved by the browser, byte order mark | Works |

**Breaks and traps left (not fixed, say or avoid them in the demo)**
1. Plain `dev.cmd` cannot start an empty demo: it seeds a database without users. Use Javeria's steps (`devdb reset --no-seed`, `create_admin`, `dev.cmd`). README is not updated.
2. Sessions are created from today only, so a class made in the demo needs a weekly session on today's weekday, or no attendance can be taken and the attendance report is empty.
3. Invoices and alerts need a terminal command; there is no button.
4. No page links a parent to a child (cut): a parent invited in the demo sees no invoices.
5. No terms page and no tutor grade pages: from empty there are no term headings and no "Latest grade" tile unless both are made through the API.
6. Admin menu "Notifications" says "Not built yet ... planned for Sprint 2" (Qurat ul Ain's `NotBuilt.tsx`). Tutor "Grades" and student "Alerts" say "(soon)".
7. PWA install: cut.

**Second-person run: S2-11, `GET /api/student/dashboard` (contract 19) and `/home`**
Seeded database. Past sessions marked through the tutor API, two grades through the tutor grade API, fees through the API, real generation for 10 Nov and today, one invoice paid by test card. **By SQL:** two students renamed (accented, Urdu), tax 16.5, one marked session cancelled, one future mark inserted, November invoices given a November issue day and one an earlier due day. Expected values computed in my script from the raw rows.
| Check | Result |
|---|---|
| Keys as in 19; history equals the raw marks with term names, cancelled and future marks left out, newest first | Pass (11 of 13 rows listed) |
| Present, absent, whole percent half up | Pass |
| Upcoming: today and 13 days, own enrollments, nothing for the ended Chem 2; ended enrollment marked Ended with its history | Pass |
| Amount due equals the database and `/api/me/invoices`; latest grade is the one saved last | Pass |
| Another student with ids in the address gets only their own; other academy's student sees only their class | Pass |
| Admin, tutor, parent, Platform Admin 403; no session 401 | Pass (pending account not tried) |
| Page: tiles, counts of history and upcoming rows equal the API, term heading, ended wording, 360 and 1280 px | Pass (screenshot looked at) |
**No defect in her API.** Not run: a real phone, a screen reader, a very long history.

**Second-person run: S2-12 report pages (screens 27, 28, 30, 31)**
| Check | Result |
|---|---|
| 27: from the menu; class or student not chosen, end missing, end before start, over 366 days | Pass, messages on the page |
| 28: academy (Nov, Dec, Q4, two-day custom), one class (Q4), one student (Q4): title and every cell equal my numbers | Pass |
| 30: academy (Nov, Dec, Q4), one class, one student: cards and totals equal my numbers | Pass |
| CSV: downloaded file equals the API reply (attendance), starts with the byte order mark, rows equal my numbers | Pass |
| CSV opened in Excel: columns right, accented and Urdu names unharmed, amounts right | Pass (F1 confirmed fixed) |
| 31 empty period: "No data", no Export; reload, New report, Back | Pass |
| Typed addresses (other academy's class and student, junk id, missing date): error with Try again, nothing leaked | Pass |
| API blocked then Try again; tutor and student Access denied; 360 px, and 1280 px on form and revenue | Pass |
**No defect that blocks.** Remarks: the result page does not say which class or student was chosen (F3, still open); charts of 28 and 30 are not built. Not run: API session expiring on the page, a very large academy.

**Screen 25 re-check (her fix):** on an invoice with a declined and a successful attempt each row shows date, gateway, reference, amount, result and the reason; Paid, no reminder button; an unpaid one says "No payment attempts yet." and its reminder writes a mail. 360 and 1280 px. **Passes; my Day 6 defect is closed.**

**Problems hit:** my scripts first used a wrong table name, column names and the fake-card address; fixed in the scripts, not the product.
**Not done / limits (said plainly):**
- **S2-11 is not Done:** the PO wrote it can be accepted in reduced scope on a passing run of `/home`; the run is above, her acceptance is not written yet. My page changes of today have no run by another person after the last edit (her walk saw `/home` with the term headings, listed as her own work). No grades list, no choice of term, no parent dashboard.
- S2-24: In Progress. S2-26 my paragraph: not started (Day 8).
- The payment pages' change of Day 6 and today's F4 and parent wording have only my own runs after the edits.
**Blocked on:** None
**Asks (for teammates):**
- Qurat ul Ain: (1) S2-11 and S2-12 verdict from the runs above. (2) If you have ten minutes, look at `/home` once more and the F4 behaviour. (3) `NotBuilt.tsx` wording on Notifications.
- Abdul Rehman Javaid (Day 8): README for the empty-database start (Javeria's steps) and point 2 above; F3 is still open.
- Javeria: nothing new from me.
**Plan for tomorrow (Day 8):** demo of the sign-up, student and payment pages at the Review, my S2-26 paragraph, retrospective.
**Hours:** worked about 4 of 4 planned
