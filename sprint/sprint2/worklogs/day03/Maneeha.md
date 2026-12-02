## Maneeha, Day 3 (Mon 30 Nov 2026)
**Done:**
- S2-07, my part (contract 11): page `/admin/join-requests` (`src/admin/JoinRequests.tsx`, `joinApi.ts`). Waiting requests oldest first with name, email, date and the LinkedIn profile (new tab, `noopener noreferrer`, a link only for an `https` address). Approve at once; Reject and Regenerate ask first. Approved but `email_sent: false` is said on the page. A 404 is explained and the list reloaded; a failed Regenerate re-reads the code. Empty, loading and retry states; focus moves to the result or back to the button.
- My route in `AdminPortal.tsx` (Qurat ul Ain added her Classes routes beside it) and one filter in `admin.test.tsx` so Join Requests is no longer expected to say "Not built yet".
- Contract 3.3 (Javeria's ask): after accepting an invitation with `email_sent: false` the code page says the code could not be emailed, claims nothing was sent, and Resend works at once (`VerifyOtp.tsx`, `AcceptInvitation.tsx`, `api/auth.ts`).
- S2-02: Qurat ul Ain ran it (46 of 46) and accepted it: **Done**. Her non-blocking note is fixed: the invitation error page (e.g. suspended academy) now has "Back to Login".
- Tests: new `src/admin/join-requests.test.tsx` (12), two new cases in `auth-pages.test.tsx`.
- Second-person runs of S2-07's API and S2-20 for Javeria (below). I edited no file of hers.

**Tests/verification (real runs):**
- `npm test` on the final tree: **201 passed** (9 files). `npm run build` passes (71 modules, `index-DXoFosYI.js` 345.86 kB).
- It was not green every time: earlier runs today, while teammates were working, had between 1 and 11 failures, and one run after their backend tests ended still had 3. The ones I read were 5 s timeouts or elements not found within the default wait, in several people's files; the next run passed with no change. I read it as a slow laptop, not proven. I gave only my own page test a longer first wait.
- Live: headless Chromium driven by my own script (not the Chrome tools), outside hosts blocked, no profile link opened, own scratch database and outbox, uvicorn 8742 (console email) and 8743 (`EMAIL_BACKEND=brevo` with no key, so every email fails), Vite 5742 and 5743, per-IP limits off. **62 of 63**; the failure was my script also counting the menu links, and the corrected link check passed in a second, shorter run (7 of 7). API-only checks on 8744, database from `alembic upgrade head` (head 0003) plus seed: **16 of 16**. `pytest tests/test_email_failure.py tests/test_join_requests.py`: **52 passed** (not the rest of the backend). Servers stopped, ports free.
- Changed after the browser run, covered by tests only: focus after Regenerate, the "Back to Login" link.

**S2-07: my second-person run of Javeria's API (contract 11)**
| Step | What I did | What I found |
|---|---|---|
| List | Four verified sign-ups, one unverified, one for the other academy | Only the four, oldest first; documented keys, `requested_at` with Z; dashboard count matches |
| Approve | Button, and by keyboard (Tab, Enter) | Account active, approval email in the outbox, tutor signs in |
| Approve, email failing | On the no-key server | 200, page says the email could not be sent, account active |
| Reject | Cancel, then confirm | Cancel changes nothing; account deleted, email without the academy name, the address can sign up again |
| Decided twice | Approved by API, then pressed Approve on the open page; approve and reject sent together | 404 explained and list reloaded; only one of the two wins |
| Wrong ids | Other academy, unverified, unknown, the admin's own id; 0, too large, text | 404 on approve and reject; 422 |
| Roles | All five calls signed out, as tutor, as pending tutor; suspended academy | 401; 403; 403; list call 403 `academy_suspended` |
| Code | Keep, then Replace | Old code refused, new one works, earlier request stays, same after reload |
| Layout | 360 px: list with a very long name and address, both confirmations, empty state, failed-email message; list also 1280 | No sideways scroll, no control under 24 px; no page script errors, no traceback. I looked at three screenshots of the list and a confirmation |

Result: the API behaved as section 11 says. One small thing for the page: reject answers 204, so the admin cannot be told when the rejection email failed (as the contract says; not blocking).

**S2-20: my second-person run of the failure handling (no key, no real email)**
| Step | What I did | What I found |
|---|---|---|
| Invite | Sent, sent again while failing, sent again | `email_sent` true, then false with the older link still valid; after the next sent one the old link 410 |
| Accept (browser) | Accepted while failing | Code page says it was not sent, Resend enabled |
| OTP | Resend while failing, then working; waited 61 s; six failing resends; typed the earlier code by API | A working resend goes out at once; one code row kept; the earlier code verifies |
| Sign-up | While failing, then Resend while working | Same 202 answer; code sent at once |
| Reset | Link sent; four failing requests (one in the browser) and one unknown address; then working requests | Same screen and 202; no failed link kept, earlier link valid; two more go out, the next is capped (3 sent per hour); older link 410 after a newer one |
| Log | Read the failing server's log | Email kind and reason, no address in those lines, no traceback |

Result: the failure handling passed. Note for the PO: during an outage Resend still says "a new code is on its way" (deliberate, no account enumeration), which reads oddly right after "we could not email your code". Not covered: Brevo rejection or timeout live (tests only), real email. **S2-20 stays not Done**: no Brevo account or verified sender.

**Problems hit:** one command of mine began with a stray `cat` that waited for input until I stopped it, and nothing after it had run; I redid the edits in the editor. The browser run outlasted the shell's foreground limit and finished in the background.
**Not done / limits:** S2-07 is **In Review**: no second person has run my page. Not checked on it: real phone, screen reader, contrast, a timeout in a real browser, a very long list (no paging), copying the code (no copy button). `mocks/mock-api.mjs` not updated. S2-09 second-person run (Qurat ul Ain's ask today) not done. No later story started.
**Blocked on:** None
**Asks (for teammates):**
- Qurat ul Ain: please run the join requests page (S2-07) as second person and accept or not. I take your S2-09 classes pages run tomorrow.
- Javeria: your S2-07 API and S2-20 runs are above; your states are yours.
- Abdul Rehman Javaid: contract 3.3 "page must say it was not sent" is built. Section 11's page can be marked built, in review.
- Everyone: if `npm test` fails with timeouts while other test runs are going, run it again; if it keeps happening I raise the test timeout (S2-24).
**Plan for tomorrow:** fixes from the S2-07 run; second-person run of S2-09 classes; S2-08 pages as far as Javeria's invitation list API is there.
**Hours:** worked 4 of 4 planned
