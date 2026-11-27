## Maneeha, Day 10 (Sat 14 Nov 2026, Sprint Review and Retrospective)
**Done:**
- No code changed today (freeze). No demo-breaking bug was reported by anyone before I wrote this, so I started no server.
- `sprint/standups/day10/Maneeha.md`, this worklog, `sprint/state/Maneeha.json`.
- Sprint Review part and retro input below.
**Tests/verification (real runs, `app/frontend`, 21:23 today):** `npx tsc -b` clean; `npm test` **65 passed** (3 files, 22 s); `npm run build` passes (51 modules, `index-6jYdeHu7.css` 16.12 kB, `index-QyhSgl2q.js` 305.08 kB, the same JS bundle name as my Day 9 preview smoke, so nothing changed since). Not run today: backend pytest (not my area; Abdul Rehman Javaid and Qurat ul Ain reported 209 passed on Day 9), any browser run.
**Problems hit:** none today. Open from before: I never saw the Math 101 link fix (`tap-link`) myself at 360 px after Qurat ul Ain's change; I only re-measured all links on the schedule in my own tab on Day 9 (all 24 px or more).
**Blocked on:** None
**Asks (for teammates):** Qurat ul Ain, please amend `po-acceptance-final.md` for S1-17 if you accept my Day 9 line. Abdul Rehman Javaid, S1-15 is yours and Javeria's; I wrote nothing about it.
**Plan for tomorrow:** Sprint 2 planning (not part of this run). Start with the parked `client.ts` items.
**Hours:** worked 2 of 4 planned (frozen day: checks, demo, retro)

### Sprint Review: my part (about 3 minutes, demo parts 1 and 2 plus the under-the-hood tab)
What I show, in this order. One browser profile, `localhost` only, one backend, sign out between roles (shared cookie, see below).
1. **App shell and design system.** One layout for every page: the same card, buttons, inputs, error banner and the demo-date banner. Routes are protected: a logged-out visit to `/teacher/dashboard` goes to `/login`, a student on a teacher URL gets the Access denied page (screen 08).
2. **Auth pages (screens 01 to 07).** Login with the exact wrong-password text "Incorrect email or password. Please try again." (same for an unknown email). Invite accept (name read-only, "Must be at least 8 characters.", "Passwords do not match."), OTP with the resend countdown and "4 attempts left", forgot (neutral message), reset, and the "isn't valid" screens for a used invite or reset link. I will not repeat the wrong password five times (lockout).
3. **Role landing pages.** Tutor goes to the real Teacher dashboard, admin to the Sprint 2 placeholder ("Coming in Sprint 2", name, academy), sign out returns to `/login`. I say clearly: only the tutor portal is real.
4. **Accessibility.** Visible 2 px indigo focus outline on every stop; real Tab and Shift+Tab walks in Chrome on login and attendance (earlier days) and on invite, OTP, forgot, reset and invalid-invite (Day 9); no keyboard trap; Enter submits; focus moves to the first field or the confirmation panel; small links at least 24 px high; axe checks inside the tests. What it does not cover: no screen reader, no contrast tool, no real phone.
5. **Tests and build.** `npm test` 65 passed (Vitest, React Testing Library, axe), `tsc` clean, `npm run build` passes, and the `npm run preview` smoke of the production bundle (deep link works, `/api` proxy works). I will not run the full suite live; I show today's numbers.

Questions I expect: "Why no Playwright?" The story allowed Vitest + RTL + axe plus hand runs in Chrome. "Is it mobile ready?" Measured in 360 px and 390 px iframes with no overflow, but not on a real phone, and Chrome window resize does not work in our setup, so no real narrow window either.

### Retrospective input
**3 went well**
1. Review findings turned into tracked work. Javeria's and Qurat ul Ain's reviews of my pages found real things (an invite text naming a screen that does not exist, a 19 px link, focus after submit) and each one was fixed or written down with a reason. Nothing was hidden.
2. We stopped claiming "done" without evidence. "Built" versus "accepted" (90 of 103) felt harsh on Day 7, but the written second-person lines are why I trust the number now. My own states only moved after I could quote a sign-off.
3. Private ports and private scratch DBs for real-browser runs. Nobody lost a database, and tests plus build stayed green (65 tests) every day after Day 5.

**3 to improve**
1. **The shared `localhost` cookie.** Cookies are per host, not per port, so one person's login or logout kills everyone else's session. It cost me, Abdul Rehman Javaid (twice) and Javeria time on Days 8 and 9, and she lost a Sign out to it. We documented it instead of fixing it, and the shared dev secret key makes it worse.
2. **I parked Javeria's `client.ts` findings** (global `account_disabled` handling, 422 text on `/teacher/sessions/abc`, fetch timeout, Retry-After fallback). The reason was honest (shared code, and I could not re-verify in a browser before the freeze), but it means a disabled user in an open session can still see odd errors. I also never clicked the auth pages at 360 px.
3. **Our testing limits and the in-review bottleneck.** Window resize does not work here, so every phone-width check is an iframe; no real phone, no screen reader, no contrast tool. And S1-15 and S1-17 sat open because the second person's line came late, not because code was missing. We waited for each other on Days 8 and 9, and a scratch folder name clash (`d9/outbox`) mixed our outboxes.

**2 action items for Sprint 2**
1. (Maneeha, first week) Do the parked `client.ts` items as one small story with tests: `account_disabled` mid-session, readable 422 text, fetch timeout, Retry-After fallback. Put the 360 px click-through of the auth pages in its Definition of Done. Also add personal ports and "use 127.0.0.1 for the second tester" to the README, and a name in every scratch folder.
2. (Team, Abdul Rehman Javaid as Scrum Master) Add a "second-person run" column to the board and name the reviewer on the first day of each story, so nothing waits in In Review at the end. Only the PO's accept moves it to Done.
