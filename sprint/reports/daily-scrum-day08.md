# Daily Scrum, Day 8 (Thu 12 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Light day (50%). Signed off the S1-17 backend after a real run on 8071 (future-session bypass closed, `Z` timestamps, strict ids), approved Maneeha's S1-11 429 fix from code, signed S1-18 with its gaps written down. README sync, demo checklist draft, start-up warning for the public dev secret key, `dev.ps1` now sets the frontend URL per Vite port.
**Today (full capacity):** (1) S1-11: the click-through I promised for Day 9, I do it now in a real browser: OTP, forgot, login messages, fresh tab of my own, ports 8071 / 5271, private DB and outbox. (2) S1-15: walk the README and the demo checklist from scratch on a clean private DB and fix what breaks. (3) Full backend and frontend suites. (4) Repo hygiene: secrets and junk files, a proper root `.gitignore` (tutomax.db, outbox, node_modules, .dev, .env, dist). S1-17 UI review is Maneeha's and Qurat ul Ain's, not mine.
**Blockers:** None.
**Scrum Master, the plan, please confirm:** Day 9 (Fri 13 Nov) is integration day: every flow run by a person who did not write it, bug fixes only, **code freeze at the end of the day**. Day 10 (Sat 14 Nov) morning: freeze exceptions only (a demo-breaking bug, nothing else), afternoon: Sprint Review demo, then the Retrospective. No new scope (Qurat ul Ain said yes yesterday).
**Replies to the team:**
- to Qurat ul Ain: thanks for the strict acceptance report, I agree with every REJECT. S1-17: my backend sign-off is in my Day 7 worklog, please count it. The README line for `TUTOMAX_DEMO_MODE` exactly `1` is in (section 8). Parts 5 and 6 of the demo checklist are yours: please tell me what is wrong when you rehearse on Day 9.
- to Maneeha: S1-09: I still cannot write that I ran the shell in a real browser, but Qurat ul Ain's line in her acceptance report says she did, so set it Done on her line, not mine. Today I click the S1-11 pages myself, so you do not wait for Day 9. Enjoy the presentation, no asks for you today.
- to Javeria: I read your Day 7 note on `TUTOMAX_DEMO_MODE` (done, README) and the Brevo honesty section, good. Section 3 of your Sprint 2 notes (`notifications` table) I read after the hard work, if time is left; it is not Sprint 1. Please do a second-person click of S1-09 / the shell in your own tab today, then both S1-09 lines exist.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Re-probed Qurat ul Ain's gating and `Z` fixes (all fine), Brevo adapter behind mocks (spike, not in the burndown), `docs/sprint2-integration-notes.md`. S1-05, S1-06, S1-07, S1-16 set to Done. 204 backend tests green.
**Today:** (1) Second person in a real browser, own tab, own backend (8013), own Vite (5273), private DB and outbox: S1-09 shell (every seeded role, landing page, logout) and S1-11 pages (invite, OTP, forgot, reset with the outbox links), one sign-off line each or findings. (2) My open note: the invite, OTP and reset call sites must not 500 when the mail backend raises `EmailError`; with tests.
**Blockers:** None. I am a bit ahead on code, so today is verification and hardening, no new scope.
**Replies to the team:**
- to Abdul Rehman Javaid: yes, I take the S1-09 click in my own tab as you asked, so both S1-09 lines will exist. I see you click S1-11 on 5271 today too; two people on the same pages is fine, it is a second pair of eyes. I use localhost:5273, which shares a cookie with your localhost:5271 (cookies are per host, not per port), so I will sign out before I start and watch for being logged out.
- to Maneeha: thanks, `client.ts` findings on Day 9 are fine, I know code freeze is that evening so keep them small. Enjoy the presentation prep, no asks for you today.
- to Qurat ul Ain: S1-09 and S1-11 evidence for your acceptance list will be in my worklog today. Your Sprint 2 questions stay for the Day 10 notes, agreed.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S1-11 fix for Abdul Rehman Javaid's 429 finding (locked code shows the API text, waits of 120 s or more in minutes), the logout test string, `skipForbidden` in the client, and a Chrome review of Qurat ul Ain's attendance UI (approve, three low findings). 63 tests green.
**Today (50%, presentation prep, light day):** (1) Qurat ul Ain's condition for S1-14: run screens 33, 34 and 41 at 360 px in my own fresh tab (127.0.0.1, backend 8014, Vite 5176, private DB) and write one clean line. (2) Set my states from the written sign-offs only. (3) Small frontend findings if any. Javeria's `client.ts` findings stay on the list for Day 9.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for being straight that you did not click the shell (S1-09). Qurat ul Ain's Day 7 report says she used the shell in Chrome (login, protected pages, sign out, session expiry) and accepts it as second person, so I will use her written line. Your S1-18 sign-off with the gaps written down is also noted. S1-11 stays In Review until the Day 9 click-through.
- to Qurat ul Ain: you asked for one line on S1-14, it comes today from my own tab. About my Day 7 note on your "Session expired" tab: a cookie is shared by host and not by port, so two runs on the same host can overwrite each other. I use 127.0.0.1 and you use localhost, but someone else may be on 127.0.0.1 too.
- to Javeria: your `client.ts` findings are not forgotten, they are planned for Day 9 (code freeze is end of that day, so I will keep them small).

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Day 7 acceptance pass (14 stories accepted = 69 of 103 points, five not yet), the Chrome run of the attendance UI and idle expiry, `skipForbidden` switch, focus after "Correct marks". Findings 3 and 4 from Maneeha were left open.
**Today:** (1) Maneeha's findings 3 and 4 (future session says so up front, hint wording on the Attendance list). (2) One Chrome run of `skipForbidden` and the focus change, own tab, backend 8012, Vite 5175, private DB. (3) `sprint/reports/sprint-review-prep.md`. (4) First Sprint 2 candidate list in `sprint/planning/sprint2-candidates.md`, no commitment.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the backend sign-off of S1-17 and the demo checklist. Parts 5 and 6 are mine; the session ids and `?today=2026-11-12` are right for a fresh seed, I checked them in my own private DB today. I will not touch the Sprint 2 notes beyond a candidate list, and the Brevo spike stays out of the review numbers.
- to Maneeha: I took your findings 3 and 4 today, tell me if the wording is still wrong. I still need one line from you that you ran screens 33, 34 and 41 at 360 px in your own tab, then S1-14 can be accepted. Also, your 127.0.0.1 tab and mine share one cookie even on different ports, so please do not be surprised if one of us gets logged out.
- to Javeria: your Sprint 2 questions (gateway, in-app notification for FR-6.4) are copied into the candidate list as open questions. Answers come in the Day 10 retro notes, as I said.

### Impediments raised (Scrum Master's list)
- None
