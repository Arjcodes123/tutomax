## Maneeha, Day 2 (Fri 27 Nov 2026)
**Done:**
- S2-02 in `app/frontend/src/api/client.ts`:
  - 403 `account_disabled` and `academy_suspended` on any signed-in call (`skipForbidden` does not skip them): the user goes to `/login` and sees the API's message (`auth/AuthContext.tsx`, `pages/Login.tsx`). The same message shows when `/me` finds it on first load. No logout call, so a suspended academy's session can be used again after reactivation (contract 9.5).
  - 422 `validation_error` on a request without a body now reads "This page or record is not available. Check the address and try again." Form submits keep the API text and fields. `ForgotPassword.tsx` now puts a server error under the email field, `VerifyOtp.tsx` shows the field's text in its alert.
  - Fetch timeout of 20 s, body included, code `timeout`, "The server took too long to answer. Check your connection, then try again."
  - `Retry-After` header (seconds or date) used when the body has no wait; a 429 without our JSON counts as `rate_limited`.
- S2-02 360 px: found that a long email address widened the page (457 px after "Reset link emailed", 444 px on the code page). Fixed in `layouts/AuthLayout.tsx` (text may wrap inside the card).
- New `app/frontend/src/test/client.test.tsx` (21 tests).
- S2-10 second-person run for Qurat ul Ain (below). I edited none of her files.

**Tests/verification (real runs):**
- `npm test` **178 passed** (7 files; 155 at the start, 21 new are mine, the rest came with the admin tests while I worked). `npm run build` passes (66 modules, `index-Cy9YMfTa.js` 329.81 kB). `npx tsc -b` clean.
- My first `npm test`, before I changed anything, had 3 failures in 2 files while teammates were editing: one was an admin test that did not yet expect the new dashboard call, and at least one was in `signup.test.tsx`. The next run had only the admin one and the last run none. I did not find out why the sign-up one failed (a slow-machine timeout is my guess).
- Browser for both runs: headless Chromium driven by my own script (not the Chrome tools), my own uvicorn on 8741 with a scratch database and outbox, Vite on 5741, per-IP limits off. Servers stopped, ports free.
- 360 px, final run: 27 screen states measured (login, field and wrong-password errors, forgot x3, reset x4, invitation x3, code page x3, sign-up x3, waiting x2, session expired, 403, not found, three login messages): every one scrollWidth 360, nothing past the edge, no link, button or input under 24 px. I looked at the screenshots.
- Client fixes against the real API: academy suspended during an admin session -> `/login` with the text, still there after reload, same session works after reactivation; tutor deactivated (set in the database) -> `/login` "This account has been deactivated."; `/teacher/sessions/abc` and `/abc/attendance` give readable texts. Header-only 429 and the hung request were made by intercepting the browser's request: "Try again in 15 minutes.", and the timeout message after 20.2 s with the button usable again. No page script errors.

**S2-10 second-person run (Qurat ul Ain), her files as saved up to 00:44 on this laptop**
| Step | What I did | Result |
|---|---|---|
| Admin login, 1280 | Typed the seed admin into `/login` | `/admin/dashboard`, "Good morning, Bright Minds Academy" |
| Figures | Compared with my own SQL counts | 4 classes, 8 students, 0 requests: match |
| Menu | Clicked all 8 entries | Right address, heading, title and current mark; the 7 after Dashboard say "Not built yet" |
| Addresses | `/admin`, `/admin/zzz`, `/`, reload, Back | All as expected; `/admin/classes/5` shows the Classes placeholder |
| Keyboard | Tab through the page, Enter on Classes | Logical order, focus outline on every control, Enter opens the page |
| Data changes | Deactivated Chem 2; pending tutors: verified, unverified, and one in Northside | 3 classes, 8 students, "waiting: 1": match SQL; the link opens Join Requests |
| Phone 360 | Dashboard, all 7 pages, sign out and in | No horizontal scroll, menu links 32 px high, nothing under 24 px; 768 also fine |
| Failure | Dashboard call answered 500 by interception, then "Try again" | Message, dashes and no invented figures; retry loads the figures |
| Other roles | Tutor, parent, student, platform admin on `/admin/dashboard` and `/admin/users` | Access denied, API 403 `forbidden` |
| Pending, no session | Pending tutor; signed out | `/pending` and 403 `account_pending`; 401, `/login`, back to `/admin/classes` after sign-in |
| New academy | Onboarded one, accepted the invite and entered the code in the browser | Screen 10 empty state at 360 and 1280, no other academy's data; button opens Classes; shows "waiting: 1" after a pending sign-up |

Also `python -m pytest tests/test_admin_dashboard.py`: 8 passed (I did not run the rest of the backend).
**Result:** the S2-10 criteria passed in my run. Findings for Qurat ul Ain, none blocking:
1. Screen 09 differs from the wireframe: no revenue chart or recent activity, and the subtitle is "Academy dashboard" instead of "Here's what's happening this week".
2. At 360 px the wrapped menu is 153 px high and the heading starts at 264 px. Usable; a collapsed menu would be nicer.
3. From reading the code, not run: an academy that deactivates all its classes gets "start by creating your first class" again and loses the tiles. It matches contract 12.1, only the wording may be wrong then.
Not covered: real phone, screen reader, an enrollment that starts or ends today.

**Later the same day, S2-06 Done:** Qurat ul Ain ran S2-05 and S2-06 in headless Chromium (her worklog: 83 of 84 checks passed, the one failure was her script's address) and, as PO, accepted S2-06. With her run, `npm test` 178 passed and the build passing, I set S2-06 to Done. Not covered by the acceptance: real phone, screen reader; approve, reject and the admin's view of a request belong to S2-07 (she simulated the decisions in the database). Her non-blocking note, a "sign up again" hint on the sign-in page after an unfinished sign-up, is not done.

**Problems hit:** one long shell heredoc failed on quoting (wrote the edit script as a file); my browser script failed twice on my own mistakes (seed password name, quoting) before the first real run.
**Not done / limits:** S2-02 has no second-person run, so it is In Review, not Done. The invitation and code pages of a suspended academy were not run in the browser. "Password updated" has no heading (seen today, not changed). `mocks/mock-api.mjs` not updated. S2-07 not started.
**Blocked on:** None
**Asks (for teammates):**
- Qurat ul Ain: your S2-10 run is above; whether it goes to Done is your call, and re-check if you changed admin files after 00:44. Please be my second person for S2-02. On your attendance page a hand-typed bad id now shows the new 422 text; change it if you want your own.
- Abdul Rehman Javaid: contract 9.5 can mark the frontend part Built. A live session of a suspended academy now shows the message.
- Javeria: if the S2-20 changes add something to invite replies that a page should show (such as "email not sent"), write it in the contract before S2-08.
**Plan for tomorrow:** fixes from the S2-02 run; S2-07 join requests page once Javeria's API is there.
**Hours:** worked 4 of 4 planned
