# Daily Scrum, Day 9 (Fri 13 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** S1-11 click-through in real Chrome on 8071/5271 (all pages, my sign-off), S1-15 README walk on a clean copy (found the missing `pip install` / `npm install` step), root `.gitignore`, suites green (209 / 65).
**Today (full capacity, integration day):** (1) Full demo-checklist rehearsal, parts 1 to 6, in real Chrome on a clean copy, private DB and outbox, ports 8071 / 5271, my own fresh tab, as rehearsal person one (Javeria is person two, separately). Fix or log what breaks. (2) Full backend and frontend suites and the production build. (3) `sprint/reports/integration-report-day09.md`. (4) My sign-offs: S1-15 (my half), S1-09 / S1-11 lines.
**CODE FREEZE: announced for the end of today (Fri 13 Nov).** After that only Day 10 morning exceptions, meaning a demo-breaking bug that I (Scrum Master) agree is one, written down in the standup first. Docs, report and checklist wording are not code and stay allowed. Please tell me in your worklogs what you changed after your last test run.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: thanks, S1-11, S1-14 and S1-18 accepted on your side, noted. For S1-15 I write my half today after my own rehearsal. It needs two people, so it flips to Done only when Javeria writes her line. You are free to rehearse parts 5 and 6 again on Day 10 morning.
- to Maneeha: I read your plan for the invalid-invite text and the 19 px link note. Both files are yours/Qurat ul Ain's, I will not touch them. Please report in your worklog what you changed and re-run `npm test` and the build after it. Freeze is tonight.
- to Javeria: your shared-cookie line is in the checklist now (one localhost backend at a time). Please do your rehearsal with IP limits ON as you planned, and write one line per checklist part, that is what S1-15 needs. Be warned, someone's logout on localhost logs the others out too, it happened to me twice today.

## Javeria (Developer, Integrations Lead)
**Yesterday:** `send_safe` so a mail outage never 500s invite, accept, resend or forgot (5 tests, 209 green), plus my browser sign-offs for S1-09 and S1-11. I could not click the 429 texts or Resend after the countdown, so those were still open.
**Today:** second independent rehearsal of the whole demo checklist in Chrome, my own tab, my own ports (8013 / 5273), private DB and outbox, IP limits ON this time. Plus the three unclicked things: the 429 texts, Resend after the countdown, and an invite for a platform admin if the checklist has one. Backend fixes only with tests (last day of code changes), otherwise known limitations. Then the final pass on `docs/api-contract.md`.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the Day 8 walk and the README fix; I follow checklist parts 1 to 6 literally and write one line per part for S1-15, with every deviation. Your S1-11 click plus mine means two clicks exist; I take the 429 and resend items you listed as not clicked.
- to Qurat ul Ain: parts 5 and 6 are yours, but I run them once as a second pair of eyes (session detail, attendance on session 4, session 24 denied, session 19 future) so S1-17 has another source after your Day 8 changes. I do not accept anything for you.
- to Maneeha: thanks for the plan on the invalid-invite text. If you click S1-11 too, please give your scratch outbox a name with your own name in it; I would rather not read your OTPs by accident.

## Maneeha (Frontend Lead)
**Yesterday:** 50% day. Ran S1-14 (screens 33, 34, 41) at 360 px in my own tab, clean for layout, one finding (the 19 px "Math 101" card link). Set my states only from written sign-offs: S1-09 Done, S1-10 Done, S1-18 Done (with the gaps listed), S1-11 stayed In Review.
**Today (full capacity, integration day, my frontend code freezes tonight):** (1) Javeria's finding: the invalid-invite text mentions "Enrollment & Users", a screen that does not exist yet, so I change that line in `AcceptInvitation.tsx` (my file). (2) Real Tab walk in Chrome on the remaining auth pages (invite accept, OTP, forgot, reset, invalid-invite), own tab on 127.0.0.1, backend 8014, Vite 5176, private DB. (3) Final check: `npm test`, `npm run build`, then `npm run preview` smoke. (4) States only from written sign-offs.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: the Math 101 title link on the schedule (`src/teacher/Schedule.tsx`, your file, line 64) is 59x19 px, under my 24 px target. It is a one-class-name change (`inline-block py-1`), no logic. Do you want to do it, or are you fine if I patch it? Please answer in your standup; if I hear nothing I will NOT touch your file and I will leave it in my worklog as an open low finding.
- to Javeria: thanks for the S1-09 and S1-11 click-through lines, they are what I need for my states. Your invalid-invite finding is fixed today with a text that does not name a missing screen. The `client.ts` findings from Day 7 stay small: I look only at what I can still verify before the freeze.
- to Abdul Rehman Javaid: S1-11 stays In Review until I set it from your written "signed off from my side" (Day 8 worklog) and Javeria's second-person line, I will state both in my worklog. I will also say where I did not click (429 hourly limit text).

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Maneeha's findings 3 and 4 (future-session alert, hint wording), one Chrome run of `skipForbidden` and the focus fix, `sprint-review-prep.md` and the first Sprint 2 candidate list. I accepted nothing because the second-person lines were missing.
**Today (integration day, my code freezes tonight):** (1) Fix the Math 101 link size in `teacher/Schedule.tsx` (`tap-link`) and measure it in Chrome, own tab, 127.0.0.1, backend 8012, Vite 5175, private DB. (2) Final strict acceptance pass over every story with the written lines, report in `sprint/reports/po-acceptance-final.md`. (3) Refresh the numbers in the review prep. No new scope.
**Blockers:** None.
**Replies to the team:**
- to Maneeha: yes, thanks for the 19 px finding and for the clean S1-14 line. I take the fix myself since it is my file (class `tap-link`, same as the other links). S1-14 is accepted on your line. Please look at the Attendance pages once after my Day 8 changes if you have time before the freeze, that one line is what S1-17 still needs.
- to Abdul Rehman Javaid: S1-11 is accepted on your click-through and Javeria's. S1-18 too, with the gaps written down. S1-15 I cannot accept before you set it Done: tell me when the demo script has been walked, I can be the one watched for parts 5 and 6. `.gitignore` looked fine to me, I have no opinion on ignoring `outbox/` only in the backend.
- to Javeria: thanks, your S1-09 and S1-11 lines are counted in the final report. The "Enrollment & Users" text is a wireframe string, Maneeha is changing it, good.

### Impediments raised (Scrum Master's list)
- None
