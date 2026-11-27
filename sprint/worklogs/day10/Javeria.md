## Javeria, Day 10 (Sat 14 Nov 2026, Sprint Review and Retrospective)
**Done:**
- `sprint/standups/day10/Javeria.md`.
- Final full backend run (below). No code changed on Day 10, freeze respected, no freeze exception requested.
- This worklog: my Sprint Review part and my retro input. `sprint/state/Javeria.json` updated.

**Tests/verification:** `python -m pytest -q` in `app/backend`: **209 passed in 89 s**, 0 failed. Same count as Days 8 and 9 and as Abdul Rehman Javaid's and Qurat ul Ain's runs, so nothing moved after the freeze. It took 89 s against 51 s on Friday, probably because other people's servers were running at the same time; the count is what matters. I did not rerun the frontend suite (Maneeha and Abdul Rehman Javaid own the 65). I did NOT do the Swagger "Try it out" dry run, so that gap stays open (see Asks).

### Sprint Review: my part
About 4 minutes, parts 3 and 4 of `demo-checklist.md`, one backend and one browser tab, API restarted right before so the rate counters are empty.
1. **Invitation (S1-05, FR-1.3, FR-1.4).** Admin invites a tutor through the API page; I say first that there is no admin UI yet. I open the link from the outbox file: "You're invited" shows name, academy and role. A weak password gives "Must be at least 8 characters.", a mismatch "Passwords do not match." The accept body carries no role or academy, so nobody can make themselves admin. A second invite to the same email returns 201 with a new link and kills the old one.
2. **OTP (S1-06).** After setting the password the account exists but login is refused with 403 `email_not_verified`. A wrong code shows "4 attempts left", five wrong codes lock it, Resend appears after the 60 s countdown, the right code lands on the empty teacher dashboard ("Hello, New Tutor"). Reusing the invite link shows "This invitation isn't valid".
3. **Forgot and reset (S1-07).** Neutral message whether or not the email exists, link from the outbox, "Password updated", the same link again is refused, old password 401, new password works.
4. **Email service (S1-08, NFR-12).** One `EmailService` interface; the console backend writes JSON to `outbox/`; app code never knows the backend. `send_safe` means a mail outage never gives a 500 on invite, accept, resend or forgot (5 tests). The Brevo adapter is a spike tested only against mocks (18 tests), never called for real, and it is outside the acceptance and the burndown. I say that plainly.
5. **Hardening (S1-16).** Per-IP limits (forgot 10/hour, resend 10/hour, OTP verify 20), OTP lock, name length and case rules, HTML in a name stored as text, platform admin cannot be invited and cannot invite (422 / 403). I clicked the 429 texts on Day 9 ("Too many requests. Try again in 60 minutes.").
6. **Tests.** I do not run the suite live (about 90 s). I state the number: backend 209 passed, rerun by me this morning. My invite, OTP, reset, e2e and email tests are inside that count.
7. **Sprint 2 integration notes (`docs/sprint2-integration-notes.md`).** A plan, not a commitment: a real Brevo send (account, verified sender, catch `EmailError` at the call sites, K1), a notifications module with a `notifications` table and a second channel (FR-6.1 to 6.5), test-mode payment (FR-4.4 to 4.6) behind its own interface because NFR-12 wants billing separate. Invoices and fee structures must exist first. The gateway details in that file are from memory and must be checked against the real docs.

If asked, honest answers: no admin UI for invitations, no platform admin creation, no real email, counters are in memory and reset on restart, the cookie is shared across ports on one host, the 429 text is wordy. All are in the README limits and the Day 9 integration report.

### Retrospective input
**Went well**
1. The invite, OTP and reset chain works end to end and was clicked in a real browser by several people (Abdul Rehman Javaid, me, Maneeha's Tab walk), not only in pytest. 209 backend tests, and every bug found in review got a test.
2. The rule "Done only when a second person ran it and wrote it down" was annoying but honest. It showed 69 accepted points on Day 7, not what the board suggested, and it became 90 by Day 9.
3. We wrote limitations down early (README section 8, my Day 7 notes, the integration report), so nobody was surprised on Friday. Cross-area review findings (my `client.ts` notes to Maneeha, her invite text fix) were polite and quick.

**To improve**
1. **Shared cookie and ports.** The auth cookie belongs to the host, not the port, and every dev backend uses the same dev key. On Day 3 and again on Day 9 someone's login or logout killed another person's session; on Day 9 my Sign out never even reached my API. We lost hours thinking it was an app bug. We also both used a scratch folder called `d9/outbox`, so Maneeha and I had each other's mails.
2. **Review bottleneck early.** From Day 3 to Day 5 about 8 stories sat "In Review" and too few people were reviewing. I was part of it: I wrote my own stories fast and my reviews slowly. The "one written review a day" rule came after the problem, not before.
3. **Burndown miscount and generous estimates.** On Day 5 the board said 23 points left against an ideal of 51, but S1-09 was missing from Maneeha's state file and "In Review" counted as 0 remaining, so the true number was somewhere between 18 and 67. Our first estimates were also too generous, so we looked far ahead for the wrong reasons, and Day 3 went up (31 to 42) because of rework and a stale DB.

**Action items for Sprint 2**
1. **Own port block and own names, written in the README and the checklist.** One block per person (mine 8013 / 5273), scratch folders with the person's name, `127.0.0.1` for a second backend, and Abdul Rehman Javaid decides whether the cookie name or the key can be per-port in dev. Owner: Abdul Rehman Javaid writes it, everyone follows. Check: the first Sprint 2 week has no cross-logouts.
2. **Honest board from Day 1.** A "second-person run" column with a reviewer named at planning, plus a check in `compile_day.py` that fails when a backlog story is missing from every state file and counts In Review as not done. Estimate with Planning Poker using our measured pace (about 90 accepted points in 10 days, plan 60 to 70). Owners: Abdul Rehman Javaid for the script, Qurat ul Ain for the estimating rule.

**Problems hit:** the suite was slower than Friday (89 s). Nothing else; no bug found.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: S1-15 still waits on your decision about my Day 9 line. The Swagger "Try it out" dry run is not done; if you want it as a condition I can do it right after the retro on a fresh private port.
- Qurat ul Ain: my S1-17 line (sessions 4, 24, 19) is in the Day 9 worklog; Maneeha covered the list page and the hint.
**Plan for tomorrow:** Sprint 2 planning is not part of this run. My candidates: pair on C1a (invite UI) against the existing invitation API, then K1 (real Brevo) and the notifications design.
**Hours:** worked 3 of 4 planned
