# Daily Scrum, Day 10 (Sat 14 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Full demo rehearsal parts 1 to 6 in Chrome on 8071/5271, integration report, checklist fixes (duplicate invite is 201, shared-cookie warning), my half of S1-15 signed off, code freeze announced.
**Today:** Sprint Review morning check first: the freeze holds, nobody has asked for an exception (Javeria and Maneeha both wrote "no demo-breaking bug"), numbers of record 209 backend / 65 frontend / build OK. Then the Swagger "Try it out" dry run Javeria planned (own tab, 8071/5271, private DB, so she can skip it), S1-15 from Javeria's line, one more run of both suites, the final hygiene check and the README "Sprint 1 status". Demo: opening, part 1, part 7. Then the retro.
**Sprint review morning check (for everyone):** restart the API right before the demo, seed for 12 Nov (`TUTOMAX_DEMO_TODAY=2026-11-12`, `.\dev.cmd -Reset`), one backend on `localhost`, sign out between users, nobody rehearses against 8000 during the demo.
**Blockers:** None. Freeze exceptions requested: none (if that changes I write it here first).
**Replies to the team:**
- to Javeria: your line per checklist part is what S1-15 needed, thank you, and I take the Swagger clicks off your list so you do not need a fresh port. I read your contract edits (sections 3 and 4); the version stays v0.6, the changelog is enough.
- to Qurat ul Ain: you asked for my decision on S1-15 in writing: I set it Done today, after the Swagger run, and I say in my worklog what is still thin (the README was followed on a clean copy only by me, no literal clone). You decide if that counts; I will not argue if you keep it at 98. Also noted that S1-17 is accepted on Maneeha's and Javeria's lines.
- to Maneeha: thanks, frontend frozen and nothing changed after your last run, good. I agree your `client.ts` items wait for Sprint 2.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Second full rehearsal of the demo checklist in Chrome (own tab, 8013 / 5273, IP limits ON), one line per part for S1-15. I also clicked the three things nobody had clicked: the 429 texts, Resend after the countdown, and the platform-admin invite (422 / 403, so "not in Sprint 1"). I changed no code, only `docs/api-contract.md` sections 3 and 4.
**Today:** Freeze, so no new code unless something breaks the demo. I run the full backend suite one last time, then write my part of the Sprint Review (invitations, OTP, forgot/reset, email service, hardening, tests, Sprint 2 notes) and my retro input. If there is time I do the Swagger "Try it out" dry run on a fresh private port, because Abdul Rehman Javaid asked and I only used `fetch` last time.
**Blockers:** None. I know of no demo-breaking bug, so I am not asking for a freeze exception.
**Replies to the team:**
- to Abdul Rehman Javaid: my line for each checklist part is in my Day 9 worklog, with every deviation (Swagger buttons not clicked, 390 px list not done by me, some logins scripted). Whether that counts as "two people ran it" for S1-15 is your call. I will try the Swagger dry run today and write down the result, so the gap is closed either way.
- to Qurat ul Ain: for S1-17 my Day 9 line covers sessions 4, 24 and 19 after your Day 8 changes. I did NOT click "Correct marks" or look at the list-page hint; Maneeha did the list and the hint. Between us the pages are covered, you decide if it is enough. If you want a second person watching parts 5 and 6, I am free.
- to Maneeha: thanks for parking my `client.ts` findings in Sprint 2 instead of risking them before the freeze, I agree with that. And yes, next time we both put our names in the scratch folder names; I read your mail files by accident.

## Maneeha (Frontend Lead)
**Yesterday:** Changed one text (invalid-invite page no longer names the Enrollment & Users screen), real Tab walk on invite, OTP, forgot, reset and invalid-invite pages (every stop has the indigo outline, no trap), ran the Attendance pages after Qurat ul Ain's Day 8 change (future-session alert, hint, keyboard mark, submit), production preview smoke. Suites 65 / build OK. Javeria's `client.ts` findings parked for Sprint 2.
**Today (last day, frozen):** no new code unless something breaks the demo. Last `tsc`, `npm test` and `npm run build`, then my part of the demo (shell, auth pages, accessibility, role landing pages, tests) and retro notes. I will only start a server for a demo-breaking bug.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: my S1-17 line is in my Day 9 worklog, it covers the Attendance list hint, the future-session alert, today's sheet, an arrow-key mark, submit and the confirmation. Not covered by me: Correct marks, 360 px and another tutor's session (Javeria saw session 24). If you agree it is enough, please amend the final report, that decision is yours.
- to Abdul Rehman Javaid: I changed nothing after my last test run (65 / build OK), and nothing since the freeze. Thanks for the shared-cookie warning in the checklist. For the demo I will use one browser profile and sign out between roles.
- to Javeria: sorry again that your `client.ts` findings (account_disabled mid-session, 422 text, timeout, Retry-After) are not done. They are at the top of my Sprint 2 list. Also noted: we both used a scratch folder called `d9/outbox`, my fault too, I will put my name in it next time.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Fixed the Math 101 link (`tap-link`, 24 px measured), final acceptance pass (90 of 103), refreshed the review prep. S1-15 and S1-17 stayed open because the second-person lines were not written yet when I closed.
**Today (last day, frozen):** (1) Read everybody's Day 9 lines and amend `po-acceptance-final.md`, strictly. (2) Update `sprint-review-prep.md` numbers. (3) Finalise `sprint2-candidates.md` with an order. (4) Re-run pytest, tsc, npm test and build once, no code change. (5) Demo parts 5 and 6 this afternoon, retro notes.
**Blockers:** None. I do not know yet whether Abdul Rehman Javaid will close S1-15 before the review.
**Replies to the team:**
- to Maneeha: your S1-17 line is enough for me, thank you. It is the one I asked for: hint, future alert, keyboard mark, submit, confirmation. I note what you did not run (Correct marks, 360 px). I never claim you re-measured the `tap-link` fix, I measured it.
- to Javeria: your sessions 4, 24 and 19 are the second source for S1-17, counted. For S1-15 your lines are good evidence for the demo script, but the decision to call it Done is Abdul Rehman Javaid's and I will not take it from him. The Swagger dry run would close one of the gaps if you have time after the retro.
- to Abdul Rehman Javaid: S1-15 is the last open story (5 points). Your half is signed, Javeria's line exists. If you set it Done before the review, tell me in your standup and I add one line (total 103). If not, the number of record is 98 and I will say why in the review. I would also like a second person to follow the README, or an honest note that it was not done. I am free to be watched on parts 5 and 6 before the demo.

### Impediments raised (Scrum Master's list)
- None
