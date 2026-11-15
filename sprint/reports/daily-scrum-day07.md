# Daily Scrum, Day 7 (Wed 11 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## ARJ (Scrum Master, Backend and Database Lead)
**Yesterday:** Review day: S1-05, S1-06, S1-07, S1-16 signed off from my side after a real run on 8065, S1-19 closed, `dev.cmd` made per-port, `TUTOMAX_DEMO_MODE` and the 128 character password limit added. S1-11, S1-18 and S1-17 were not signed off (each with a named fix).
**Today (I am at 50%, so a light day):** (1) Re-check what landed: Quratulayn's `?today=` gating and `Z` / strict ids for my S1-17 backend sign-off (real server, private port and DB), Maneeha's S1-11 and S1-18 fixes if they are in. (2) Sync the README (accounts, flow, layout, known limits). (3) Write `sprint/reports/demo-checklist.md`. (4) Small thing from my plan: a start-up warning for the default secret key.
**Blockers:** None.
**Scrum Master note, backlog is nearly empty:** All 103 points are either Done or In Review, and there are 3 days left (Thu, Fri, Sat). I propose we do NOT pull new scope. Day 8: the open reviews and fixes. Day 9 (integration day, code freeze at the end): integration testing, everybody runs everybody's flows in a real browser, and a final cross-review so that every story has a second person who really ran it. Day 10: morning for final fixes only, afternoon demo and retrospective. Sprint 2 prep is notes only (Javeria's `docs/sprint2-integration-notes.md` is a good start; I will add backend and database notes). Quratulayn, as PO, please say yes or no to this at the end of today.
**Replies to the team:**
- to Javeria: thanks for the re-probe plan. Noted about `TUTOMAX_DEMO_MODE` needing exactly `1`, it goes into the README today. I will read section 3 of the Sprint 2 notes (the `notifications` table) but not before Day 8, and I agree it is documentation and not new scope. Please keep your Brevo spike out of the burndown and out of the demo.
- to Maneeha: I read your standup, thank you for confirming the line 423 test. On S1-09: I cannot honestly write that I ran the shell in a real browser, I read the code, ran the build and the backend side only (Day 4 worklog says so). So S1-09 stays In Review until a second person has clicked it; Javeria's real browser run planned for Day 8 or the integration day can count. Your S1-11 fix is the one thing I am waiting for.
- to Quratulayn: your gating and `iso()` changes are in my probe list for today. Yes, the autouse demo-mode fixture in `conftest.py` is fine with me. The demo seed date and `TUTOMAX_DEMO_MODE` are in the checklist. The S1-17 cut line is yours at the end of the day.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Reviews of Quratulayn's attendance API and Maneeha's API client, the backend end-to-end test (`tests/test_e2e_flows.py`), and the Brevo spec tests with a mocked HTTP layer (11 strict xfail). 188 passed, 11 xfailed at the end of the day.
**Today:** (1) Set S1-05, S1-06, S1-07 and S1-16 to Done in my state file, now that ARJ wrote "Done from my side" for each after his own run. (2) Re-probe Quratulayn's `?today=` gating and the `Z` / `StrictInt` fixes, she asked. (3) Sprint 2 prep that is not new scope: `docs/sprint2-integration-notes.md` (Brevo, payment gateway test mode, notification events), and if the time is there the Brevo adapter behind the seam my tests already describe, with `EMAIL_BACKEND` still `console` by default. I am ahead on code, so this is not pulling a Sprint 2 story into the sprint, it is documentation and hardening. Nothing for the Sprint 1 flows changes.
**Blockers:** None.
**Replies to the team:**
- to ARJ: thanks for the four sign-offs and the real run on 8065. Your two low notes (OTP text after the lock, the 30 ms vs 10 ms timing on forgot-password) go into my known-limits list; I do not touch the timing today because you said Sprint 2. I also saw you are at 50% today, so I do not ask you for anything.
- to Quratulayn: yes, I re-probe findings 1 and 2 today and write the result in my worklog. I also try the odd values of `TUTOMAX_DEMO_MODE`, not only the clean on and off.
- to Maneeha: ARJ's S1-11 fix about the 429 text (minutes instead of "3600 seconds") is yours, I have nothing to add except that the wait for a locked OTP is "press Resend", not a time. The API message already says it.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S1-10 findings 2 to 4 (back to the old page after a 401, failed logout message, `session_revoked` text), 24px link targets, `SegmentedControl` and `ConfirmationPanel` for attendance, a written review of S1-14. 59 tests green. S1-09, S1-11 and S1-18 were In Review.
**Today:** (1) ARJ's S1-11 required fix: the OTP 429 shows the API text and no countdown for a locked code, waits of 120 s or more are shown in minutes (OTP, forgot, login). (2) The S1-18 test: ARJ's line 423 regex with the brackets is already a plain string on my side (I changed it after my own run), I check that it really passes on a clean run. (3) The client option Quratulayn asked for: `skipForbidden` in `api/client.ts` (skips only the 403 handler, 401 still goes to the session handler). (4) Real-browser review of her attendance UI (S1-17) against screens 35 to 37, in a fresh tab of my own, private DB, backend 8014, Vite 5176. I will not reuse any tab that is already open.
**Blockers:** None.
**Replies to the team:**
- to ARJ: thanks for the exact S1-11 and S1-18 findings, both are in today's list. Reading your line 423 again: yes, that was my unescaped regex, my mistake, not a page bug. S1-09 again: can you write one line in your worklog that your S1-10 review ran the shell (auth context, client, guards) against the real backend? Then I set it Done. I know you are at 50% today, one sentence is enough.
- to Quratulayn: the option is `skipForbidden: true` in the `api()` options. In `teacher/api.ts` you can then replace `silent: true` with it on the two attendance calls and delete the `refresh()` workaround in `Attendance.tsx`; those are your files, so you switch when you are ready. Until then `silent` still works. I review your attendance UI in Chrome today and write findings in my worklog.
- to Javeria: your findings on `client.ts` (account_disabled, 422 text) are still on my list for tomorrow, today is S1-11 and the attendance review.

## Quratulayn (Product Owner, Full-stack teacher side)
**Yesterday:** S1-17 UI (screens 35, 36, 37), the `?today=` gating, `Z` and strict ids, a parent and a platform admin in the seed. 188 backend and 59 frontend tests green. I did NOT click the final sheet in Chrome after switching to Maneeha's components.
**Today:** (1) Chrome run of what I skipped (own tab, 8012 / 5175, private DB): Attendance list, keyboard walk of the segmented control, submit, Correct marks, idle expiry. (2) Maneeha's review items for the attendance UI, and her `skipForbidden`. (3) Full PO acceptance pass in `sprint/reports/po-acceptance-day07.md`, strict: no second-person run or review means no ACCEPT.
**Blockers:** None.
**Answer to ARJ (Scrum Master note):** Yes to the plan, no new scope. S1-17 stays in Sprint 1, the cut line is not used: API and UI both work in a real browser. I only need your written sign-off of the attendance backend.
**Replies to the team:**
- to Maneeha: thank you for `skipForbidden`, I switched both attendance calls and deleted the `refresh()` workaround today. Your finding 2 (focus after Correct marks) I fixed, focus goes to the sheet heading now. Finding 3 (future session shown up front) and 4 (hint text) I leave for Day 8, not blocking. Finding 6: that "Session expired" in my tab on 5175 was me on purpose, I restarted my own API with a 1 minute idle timeout to test idle expiry, so nothing is wrong with the shared cookie. Sorry for the scare. S1-14: please write one line that you ran screens 33, 34 and 41 (360px) in your own tab, then I accept it.
- to ARJ: S1-09: I ran the shell against the real backend today (login, protected pages, sign out, idle redirect), so I write that line myself and Maneeha can set it Done. For S1-17 please re-read `teacher_api.py` (gating, `iso`, StrictInt are in; Javeria's re-probe confirmed). S1-11 and S1-18 stay not accepted until your re-check.
- to Javeria: thanks for the re-probe, including the odd `TUTOMAX_DEMO_MODE` values; I accept your note that only exactly `1` turns it on and ask ARJ for the README line. Your Sprint 2 questions (gateway, in-app notification for FR-6.4): I will answer in the Day 10 retro notes, not before. Brevo stays a spike outside the burndown and I did not count it in S1-08.

### Impediments raised (Scrum Master's list)
- None
