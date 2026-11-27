## Abdul Rehman Javaid, Day 10 (Sat 14 Nov 2026, Sprint Review and Retrospective)
**Done:**
- **Swagger dry run of checklist part 3 with the real "Try it out" and "Execute" buttons**, real Chrome, my own new tab, `http://localhost:8071/docs`, private DB and outbox in my scratchpad (`arj-d10`), seeded for 2026-11-12, started with `scripts/dev.ps1 -Reset -BackendPort 8071 -FrontendPort 5271`. Swagger lists 18 operations. `POST /api/auth/login` as the admin: 200. `POST /api/invitations`: Execute on the pre-filled example body gives **422** ("Enter a valid email address."; the example also says `"role": "academy_admin"`, which is not allowed). After replacing the body with the checklist JSON: 201, id 1, role tutor, `expires_at` 8 days ahead. The invite file appeared in the outbox and its token is valid (`GET /api/invitations/{token}` 200 by script). I did not click the signup pages again (done Day 8 and 9).
- `sprint/reports/demo-checklist.md` part 3 step 1: added a line about the Swagger example body (docs only, no code).
- `README.md`: new section "Sprint 1 status" (98 of 103 per the PO, S1-15 stated as Done by me and pending her decision, what works, tests, hygiene, not verified).
- **S1-15 set to Done** in `sprint/state/ARJ.json`. Basis: README walked on a clean copy (Day 8), demo parts 1 to 6 by me in Chrome (Day 9), second person Javeria with one line per part (Day 9, own tab 5273, IP limits on), Swagger buttons clicked (today). Honest remainder: Javeria did not do the 390 px list or "Correct marks"; the README was followed only by me (no second person); no literal git clone because there is no git repo. Qurat ul Ain decides whether that is enough.
- Final hygiene check: no `.env*` file anywhere; pattern scan (`gsk_`, `AIza`, `sk-`, `AKIA`, `xkeysib-`, private key headers) over the project outside node_modules, dist, sprint and reference: nothing. Only a fake `api_key="k"` in a Brevo mock test. `.gitignore` unchanged and complete. Ignored dev data that exists locally: `app/backend/tutomax.db` and 3 files in `app/backend/outbox` (I did not delete them, they are teammates' state; delete before sharing a zip). No git repo, so the ignore rules were never run through `git status`.
**Tests/verification (final run, no code changed today):** backend `python -m pytest -q`: **209 passed** in 93 s. Frontend `npx tsc -b` clean, `npm test` **65 passed** (3 files), `npm run build` passes (51 modules). My uvicorn 8071 and Vite 5271 (and the dev.ps1 wrapper) were stopped after checking their command lines; nothing listens on those ports; my tab is closed.
**Problems hit:** my first Execute click on the invitation had no visible effect (the layout shifted after the 422 panel), I clicked again and only one invitation exists (id 1). The Swagger example body is a trap in a live demo, hence the checklist line. pytest was slow because it ran next to my servers. A shell heredoc with quotes failed, so I wrote these files with the editor.
**Blocked on:** None
**Asks (for teammates):**
- Qurat ul Ain: S1-15 is Done on my side, please amend `po-acceptance-final.md` or keep 98 and say why. Javeria: the Swagger dry run is done, you can drop it.
- Everyone: demo start-up as in my standup; delete `app/backend/tutomax.db` and the outbox files before sharing the folder as a zip.
**Hours:** worked 3 of 4 planned (review and retro in the afternoon)

### Sprint Review: my part
Opening (1 minute): goal, no self-registration (FR-1.3), "built" versus "accepted".
- **Part 1, login:** wrong password and unknown email give the same text. Behind it: argon2 hashes, JWT in an HttpOnly cookie, idle expiry after 30 minutes, lockout after 5 wrong tries, 403 `email_not_verified` before OTP.
- **RBAC:** every tutor endpoint checks role and academy on the server (a 403 test for each). Live: Sana opens Imran's session 24 and gets "You're not assigned to this class."; another academy's session answers 404.
- **API contract and Swagger:** `docs/api-contract.md` v0.6, Swagger at `/docs` (18 operations). I send login and the invitation with the real buttons, and I say that the pre-filled example body gives 422.
- **Part 7, under the hood:** DB models (11 tables, SQLite, written for PostgreSQL), `dev.cmd` (`-Reset`, per-port pid and log, private DB and outbox), 209 backend and 65 frontend tests plus a green build (today's numbers; I do not run the suite live, it takes 90 s), burndown, README status section.
- **Say honestly:** no admin UI for invitations, counters in memory, public dev secret key, Brevo never called, PostgreSQL never run, no real phone or screen reader test, README followed only by its author.

### Retrospective input
**Went well**
1. The rule "a second person ran it and wrote it down" made acceptance real: 69 points on Day 7, 90 on Day 9, 98 today, and nobody argued about the number.
2. Private ports, private DB and outbox per person, plus `dev.cmd -Reset`, ended the stale `tutomax.db` mess of Day 3. Rehearsals on a clean copy found things tests never would (the missing install step in the README, the wrong 409 in the checklist).
3. Publishing the API contract on Day 1 let Maneeha and Javeria build against it from Day 2, and review findings were written down instead of fixed silently.

**To improve**
1. Estimates were too generous. We were far ahead of the ideal line from Day 1 and the backlog nearly ran dry; I, as Scrum Master, only added a pacing rule on Day 2 instead of re-planning with the PO.
2. The shared `localhost` cookie and one public dev secret key: rehearsals by several people logged each other out (me twice, Javeria, Qurat ul Ain). I found it late and only documented it, which was the cheap way out.
3. Second-person evidence came on the last two days, so S1-15 and S1-17 hung in "In Review". And I clicked the Swagger buttons only today although Javeria asked on Day 8; I also never got a second person to follow the README.

**Action items for Sprint 2**
1. (Abdul Rehman Javaid) Fix the cookie clash at its root (a cookie name or dev secret per run) and make PostgreSQL with Alembic a real, estimated story, so the DB is not "never run" again.
2. (Whole team, Abdul Rehman Javaid keeps the board) A "second-person run" column and a named reviewer per story from the first day, and estimates from our measured pace (60 to 70 accepted points, as Qurat ul Ain proposes), so reviews are planned work and not a Day 9 scramble.
