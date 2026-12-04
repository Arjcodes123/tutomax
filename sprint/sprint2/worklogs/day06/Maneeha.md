## Maneeha, Day 6 (Thu 3 Dec 2026)
**Done:**
- **Second-person run of Qurat ul Ain's fee and invoice pages (screens 22 to 25):** table below. One defect on screen 25.
- **Payment pages for students and parents (S2-15, screens 48 to 51)** on Javeria's contract 16, FakeGateway only. New in `app/frontend/src/student/`: `Fees.tsx` (list with amount owed, invoice detail with attempts, card form marked "Sandbox - no real charge", confirmation, failed with Try Again, "not finished" with Check again), `payApi.ts`, `Menu.tsx`, `format.ts`, `fees.test.tsx`. Route `/home/fees/*` in `App.tsx` (shared: one import, one line). `pages/ComingSoon.tsx`: the parent's "Fees" entry is now a link. The PO's reduced S2-15 removes the real sandbox only, so I read the pages as kept; she has not said it in writing.
- The result page always asks the server (a reload shows the same; a lost answer is not guessed). Card fields have browser autofill off. No `app/payments` file changed.
- **My own bug, found by my browser run and fixed:** two submits in the same instant started two payment attempts. A lock in the card form now holds at once; new test; in the rerun the double press made one attempt.
- **S2-11:** no `/api/student/dashboard` exists today, so I did not wire or extend anything against my proposed shape. The only changes: the menu has a real Fees link, "Go to Fees" under the amount due, and the "not available yet" state says invoices are under Fees.
- **S2-24, a small slice:** axe-core inside a real browser (headless Chromium, 360 px, WCAG 2.x A and AA rules, colour contrast included) on 15 page states (login, sign-up, forgot password, student home, the five payer pages in six states, users, join requests, fee list, invoice list, invoice detail): **no violations**. Payment made by keyboard only (Tab and Enter) in the run below.

**Tests/verification (real runs):**
- Frontend `npm test`, whole tree: **269 passed, 14 files** (one run). `npm run build` passes (`index-BfBZEK5H.js` 406 kB). New: `fees.test.tsx` (15 tests, axe included); one case in `student-home.test.tsx` adjusted for the Fees link.
- **Live run:** scratch database (`app.db.devdb reset`, seed, tax set to 16.5 by SQL), own outbox, API 8872, Vite 5872, headless Chromium by my own script, outside hosts blocked, 360 px unless said. First run **102 of 104** (the double press, mine; screen 25, below). After my fix, whole run again: **103 of 104**, the one failure is screen 25. The axe run: **15 of 15**. No script errors, no traceback in the API log, servers stopped. Backend code was the working tree of today, which already held Javeria's unfinished notification changes (the reminder passed with them). I changed no backend file and ran no backend tests.

**Run of Qurat ul Ain's pages (what I ran, step by step)**
| Page | Step | Result |
|---|---|---|
| 22 list, empty | Admin, no fees; invoice list with no invoices | Empty texts; counts (0) |
| 23 add | Looked for a tax input; Save empty | Tax 16.50 % is text only; three messages, focus on Name |
| 23 add | Amount 0, 1.005, abc, -5 | Each refused on the page; nothing saved |
| 23 add | Math 101, 5000, Monthly, Enter on Save | "Math monthly was saved."; card and database agree |
| 23 add | "MATH MONTHLY" for the same class | "There is already an active fee with this name here.", stays on form, one row in database |
| 22 | Long name, academy-wide, 999.99, quarterly; 360 and 1280 px | Saved, wraps, no sideways scroll, no control under 24 px |
| 22, 23 | A Northside fee inserted by SQL; its id and "abc" on edit | Not listed; "We could not find that fee structure." |
| generation | `python -m app.billing.generate` | 15 invoices created |
| 24 | One invoice made overdue by SQL; counts; filters overdue, paid, junk; 360 and 1280 px | Counts (0 paid, 14 unpaid, 1 overdue) as expected; overdue shows one card; "No paid invoices."; junk shows all |
| 25 | Detail of the overdue invoice | 5000.00 + 825.00 = 5825.00 PKR as in the database; "No payment attempts yet." |
| 25 | Resend Reminder; then marked paid by SQL and pressed again; ids 999999 and abc | One mail saying "was due"; then "This invoice has been paid...", button gone, no mail; "Invoice not found" |
| 23 edit | Billed fee: change cycle; change amount to 6000.50 | Cycle refused under the field ("Invoices were already issued..."); amount saved, old invoices unchanged |
| 22 | Deactivate, Cancel, Deactivate again and confirm; open its edit page | Asks first; Cancel keeps it; then deactivated in database; edit says it can no longer be changed |
| roles | Tutor and student open `/admin/fees/invoices` | Access denied |
| **25 after payments** | Invoice with three real attempts (two failed, one paid) | **DEFECT:** the page only says "3 payment attempt(s) recorded." Screen 25 and contract 13.4 want the rows (date, gateway, reference, amount, result, failure message). Status Paid and no reminder button are correct. |

Result: **screens 22, 23 and 24 behave as the contract says; screen 25 is not complete.** The page was written before payments existed. It is in `src/admin/Invoices.tsx` (hers), I did not edit it. Not run: real phone, screen reader, API down on these pages, a failed reminder mail.

**Run of my own pages (not a second person)**
Student: home says the dashboard is not available and points to Fees; amount owed equals the database; only own invoices; opening the card page creates no attempt; empty form sends nothing; bad number, expiry and code show the server's three messages and the attempt stays open; declined card and insufficient funds show their reason, invoice stays unpaid, Try Again; paid with 4242 by keyboard (database: failed, failed, succeeded); paid invoice has no card form; paid in another place while the form was open: "already paid", no new attempt; all paid: "Nothing to pay"; other students' invoice and payment ids, 999999 and abc: not found. Parent: seeded parent (no link) gets the empty text about the link; a parent invited with a child through the real API (accept, code from my outbox) sees that child's two invoices with the name, pays one (database: payer is the parent), cannot open an unrelated invoice. Admin and tutor on `/home/fees`: Access denied. Layout of the payer pages fine at 360 px (list also 1280).
Not run: a real phone, a screen reader, `gateway_unavailable` and `amount_mismatch` through the pages (the first not even in a test), a suspended academy, an overdue invoice paid through the pages.

**Problems hit:** one long shell command was refused as too long, so I wrote the edit as a script file. My double-submit bug (above).
**Finding for Javeria (server, not changed by me):** in my first run two `POST /api/me/invoices/8/payments` arriving at the same moment both answered 201 and left two attempts for one invoice (payments 4 and 5; both then declined). Contract 16 says an open attempt is returned again. My form no longer sends two, but two tabs still could; I infer, not tested, that two success cards would then both go through and need a refund by hand.
**Not done / what will not fit (plain words):**
- **S2-15 pages are built but have no second-person run**, so they are not Done. No Paddle, no receipt email.
- **S2-11 is not finished and I cannot finish it:** there is no API. It has never shown real data. Unless the API exists on Day 7, it ends as "page built, API missing".
- **S2-24:** only the slice above. No Playwright test suite in the repository (my scripts stay in the scratchpad), no real phone, no full keyboard walk. I expect it to stay partly done.
- **S2-26:** my paragraph not started.
- S2-08: my share waits for a second person to try the class field in the browser (Qurat ul Ain's Day 5 run was before or without it; Abdul Rehman Javaid ran the API).
**Blocked on:** student dashboard API (S2-11).
**Asks (for teammates):**
- Qurat ul Ain: (1) screen 25: please list the payment attempts, or tell me to do it in your file. (2) Please be the second person for the payment pages: `/home/fees` as a student and as a linked parent, cards 4000 0000 0000 0002 then 4242 4242 4242 4242; and confirm that screens 48 to 51 are in scope. (3) The class field on `/admin/users`. (4) S2-11: yes or no to Abdul Rehman Javaid building the dashboard API; I need it early on Day 7.
- Javeria: the two-attempts race above; you could also run my pages against your gateway if Qurat ul Ain has no time.
- Abdul Rehman Javaid: for the Day 7 fresh-database run, the payment step now has pages. If you build `GET /api/student/dashboard`, my shape is in my Day 5 worklog.
**Plan for tomorrow (Day 7):** my part of the fresh-database run in the browser; fix what the second-person run of the payment pages finds; wire S2-11 if the API exists; S2-26 paragraph.
**Hours:** worked about 4 of 4 planned
