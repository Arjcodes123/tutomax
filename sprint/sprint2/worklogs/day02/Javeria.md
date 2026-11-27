## Javeria, Day 2 (Fri 27 Nov 2026)
**Done:**
- **Abdul Rehman Javaid's edits in my files** (`otp/router.py`, `invites/service.py`, `test_signup.py`): read, covered by the full test run, nothing to correct. A used or expired link still answers 410 before the suspension check, and a suspended academy's link is not used up. One consequence of the 401 change is finding M1 below.
- **S2-20, failure handling (Brevo mocked, no real send):**
  - A code or reset link whose email fails is removed: no 60 s wait, no use of the hourly cap, and what arrived earlier keeps working. Older ones are cancelled only after the new email has gone out (`otp/service.py`, `password_reset/service.py`).
  - A repeated invitation cancels the older link only if the new email went out. `POST /api/invitations` and the accept reply now carry `email_sent` (`invites/`).
  - Brevo adapter: key and sender are trimmed, no made-up default sender (a missing `BREVO_SENDER` is a logged failure), a key that cannot go into a header is an `EmailError` and not a 500. `EMAIL_BACKEND` is trimmed.
  - Tests: 13 new cases in `test_email_failure.py` (invite, OTP, reset, sign-up during an outage; Brevo rejected, timeout, no key, no sender, unusable key). I changed expectations there and in `test_invites.py` to the new behaviour.
- **S2-05: Done.** Qurat ul Ain's second-person run and PO acceptance are in her worklog; nothing in it blocks. Approve, reject and the admin's view are S2-07.
- **Billing split (contract 13): confirmed** (note below). S2-14 not started. S2-07 not started (Day 3).
- Second-person runs of S2-04 and S2-03 (below). I edited no file of theirs.

**Tests/verification (real runs):**
- Backend `python -m pytest -q`: **504 passed**, 0 failed, 434 s, with my changes (includes teammates' tests as they stood). No model change, so no migration. Frontend not changed by me and not run.
- `.\dev.cmd -Reset -NoFrontend` on a scratch database, new file and then existing file: seeded, health ok, `-Stop` ended it.
- S2-20 live: uvicorn on 8093, `EMAIL_BACKEND=brevo` with **no key** (fails before any network call): invitation 201 `email_sent: false`, 4 forgot-password requests all 202, no reset token kept, log names the kind and the reason, no address, no traceback.
- Browser runs: headless Chromium driven by my own script (not the Chrome tools), outside hosts blocked, uvicorn 8091 and Vite 5291, new empty database and private outbox, per-IP limits on. Final run completed, 0 page script errors, 0 tracebacks, ports free.

**S2-04 second-person run (Abdul Rehman Javaid), from an empty database**
| Step | What I did | What I found |
|---|---|---|
| Setup command | Weak password, bad email, blank name, create, same email again | Exit 1 with a readable message for the bad ones, account created once, `devdb status` up to date |
| List | Signed in as the new Platform Admin | `/platform`, "No academies yet" |
| Onboard form | Empty submit; bad currencies; tax 101, 16.555, -1, abc | Field messages, nothing created |
| Onboard | Valid, two clicks at once | One academy, code from the 31-character alphabet shown, currency upper case, invitation with role "Academy Admin" |
| Duplicates | Same name in other capitals; the Platform Admin's address; blank name by API | Both messages under the fields; 422 |
| Resend | Sent again to a corrected address | Old link "expired or was already used", new link opens |
| First admin | Accepted and entered the code in the browser | Admin dashboard empty state; academy page says "Joined", resend form gone, resend by API 409 `admin_exists` |
| Roles | All six platform calls as nobody, academy admin, tutor, student, parent, pending tutor | 401; 403 `forbidden` x4; 403 `account_pending`. `/platform` as admin and tutor: Access denied |
| Suspend | Cancel, then confirm; suspend again; resend invite | Cancel changes nothing; badge and message; repeat harmless; 409 `academy_inactive` |
| While suspended | Live sessions of 4 roles, page reload, login, open invitation, sign-up with the code, pending tutor, forgot password | All 403 `academy_suspended`; reload lands on `/login` with the text; login shows it only for the right password; invitation refused; code "not valid"; pending tutor still sees the waiting page; reset mail still sent |
| Reactivate | Pressed Reactivate | Counts and code unchanged, old session and new sign-in work, the open invitation works again |
| Layout | Screens 55 to 58 at 1280 and 360 px | No sideways scroll, no control under 24 px; I looked at five screenshots |

**Result:** both S2-04 acceptance criteria and the parts named in the story (setup command, onboard with code and invite, list, suspend) passed. Findings for Abdul Rehman Javaid:
- P1. Onboarding a second academy with an admin address that already has an **open** invitation answers 201. Two live links exist; from reading the code, whoever accepts second gets 410 and that academy has no admin until a resend to another address. I would answer 409.
- P2. From reading the code: `resend_admin_invite` cancels the older links before sending, so a failed email kills a link that had arrived. `invites/service.py` now cancels only after a successful send; the same pattern fits.
- P3. Against the wireframes: screen 55 shows the admin under the academy name instead of its own column and has no "Trial" status; screen 57 has no Users or Settings tabs (S2-22, S2-21).
- P4. Cosmetic: after correcting fields the old red messages stay until the next submit.
- Not covered: entering an email code while suspended (backend test only), the text of the unknown-academy-id pages (opened, not read), two admins onboarding at once, keyboard, screen reader, real phone, real email, README 5.2 word for word.

**S2-03 second-person run (Qurat ul Ain), manual as saved at 00:55**
| Manual part | Run in the app | Result |
|---|---|---|
| 2.1 | Login link; invited tutor with and without profile; invited student | Matches |
| 2.5 steps and messages | Whole sign-up; every message in the table, including the rate limit ("Try again in 59 minutes") | Matches |
| 2.5 Good to know | Existing address (notice email); unfinished sign-up refused at sign-in; sign up again, old code refused, new one works | Matches |
| 2.6 | Waiting page texts, Check again, Sign out, typed tutor address, OTP email without academy name, Forgot password while waiting | Matches |
| Suspension | Signed-in user, login, invitation, sign-up code, pending tutor | Matches |
| Admin guide | Menu, new-academy empty state, "waiting" count, Join Requests "Not built yet", code visible on the platform page | Matches |

Findings for Qurat ul Ain:
- M1 (also a code question, my area). An unfinished sign-up can use **Forgot password?**: the app says "Password updated. You can now sign in", and sign-in with the new password still answers "Incorrect email or password". The manual should say to sign up again. Whether such an account should get a reset link at all, or whether a reset should count as the email check, changes CR-01 behaviour, so I changed nothing: your decision.
- M2. The messages table has no row for a password over 128 characters (not run).
- M3. 2.1 "the technical team creates invitations": the first Academy Admin's invitation is now sent from the platform pages.
- M4. Acceptance criteria: no line covers CR-01 rule 1 (the six fields and the password rule); the S2-04 criteria say nothing about the setup command, onboarding fields, code, first invitation or list; the 401 for an unfinished sign-up is not mentioned.
- Not run: parent accept page, the 5 codes an hour limit, resend for an invited person without a code, the same email for another academy, entering a code while suspended, dashboard figures with classes, real email. SRS PDF not re-checked.

**Billing split, contract 13: confirmed** (mine: fee structure API, invoice list and detail API, generation without duplicates, resend reminder; his: tables, migration, money, tax, status). To settle before the Day 3 tables:
1. FR-4.1 allows a fee per class **or per academy**. A unique key per enrollment and period would charge an academy-wide fee once per class. I propose a database unique constraint on (student, fee structure, period start). PO to confirm.
2. A transfer inside a period gives two enrollments: one charge or two? The SRS says nothing about part periods (PO).
3. Invoices need a due date, or "overdue" cannot be derived.
4. Nobody is named for the pages of screens 22 to 26.
5. Resend reminder in S2-14 only sends and reports whether it went out; delivery history and retry stay in S2-19. Generation will be a function plus a command, no new scheduler library.

**Problems hit:** one heredoc failed on quoting; the social-address guard stopped a test edit sent through the shell, so I made it with the editor. My walkthrough script stopped twice on my own mistakes (it waited for the dashboard text that changed today, and for the wrong text on the forgot page), picked the wrong old link once, and hung once because I piped `dev.cmd` output.
**Not done / limits:**
- **S2-20 is not Done and cannot be:** no Brevo account or verified sender, so no real email was ever sent. No second person has run today's changes.
- No automatic retry and no delivery status (NFR-6): S2-19. During an outage forgot-password still answers "Reset link emailed", and sign-up and Resend look normal, so nothing reveals whether an account exists.
- If Brevo accepts a message but the answer times out, we treat it as failed: the code or reset link in that mail will not work and the user asks again (an invitation link does keep working).
- During an outage, a resend leaves the wrong-guess count of an older live code as it is, while for an unknown address it starts again.
- The real provider is called while the request waits (up to 10 s), which makes forgot-password timing differ more between known and unknown addresses: S2-23.
- Sign-up notice emails that fail still count towards their limit of 5 an hour.
**Blocked on:** S2-20: Brevo account and verified sender (owner).
**Asks (for teammates):**
- Abdul Rehman Javaid: P1, P2. Contract, for sections 3.1 and 3.3: "The reply has `email_sent` (boolean). false: the invitation or code email could not be sent. For an invitation the older link stays valid and the admin should invite again; after accept the account exists and Resend on the code page sends a new code." Section 4 and 5: "a code or link whose email fails is discarded and does not count towards the limits; older ones are cancelled only once the new email is sent." README section 8 still says the call sites do not handle `EmailError`; new settings: `EMAIL_BACKEND=brevo`, `BREVO_API_KEY`, `BREVO_SENDER`. S2-04: your state is yours; my run is above.
- Maneeha: when accept returns `email_sent: false`, the code page still says "We emailed you a 6-digit code" and Resend waits 60 s; please show that it was not sent and enable Resend. S2-08: show it on the invite screen too. Please be my second person for S2-20 (or tell me who).
- Qurat ul Ain: M1 to M4; billing questions 1 and 2. I read your 00:55 manual. S2-07 will use `pending_join_requests_query`.
**Plan for tomorrow:** S2-07 join requests API; S2-08 invitation list and resend if time allows; billing APIs once the tables exist.
**Hours:** all four Day 2 items, more than the planned 4 hours
