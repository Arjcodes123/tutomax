# Tutomax Sprint 2: team protocol (read this first, every day)

Second sprint of the same simulated university Scrum project. `../PROTOCOL.md` (Sprint 1) still sets the tone, tech stack,
team voices, Definition of Done and output hygiene. Where the two differ, this file wins.

Calendar time is simulated, **all code and documents are real and must work**. Do only the day you are invoked for.

## Team and working areas
| Name (file name) | Scrum role | Owns in Sprint 2 |
|---|---|---|
| Abdul Rehman Javaid (`ARJ`) | Scrum Master | `app/backend/app/{core,db,models,auth,deps}*`, new `app/backend/app/platform*`, `app/frontend/src/platform/**`, `docs/api-contract.md` |
| Javeria (`Javeria`) | Developer | `app/backend/app/{invites,otp,password_reset,email}*`, new `app/backend/app/{signup,join_requests}*`, matching tests |
| Maneeha (`Maneeha`) | Developer | `app/frontend/**` except `src/teacher/`, `src/admin/`, `src/platform/` |
| Qurat ul Ain (`Quratulayn`) | Product Owner | `app/backend/app/{teacher,admin}*`, `app/backend/app/seed*`, `app/frontend/src/{teacher,admin}/**`, acceptance, User Manual |

Shared files (`app/backend/app/main.py`, `app/backend/app/models/__init__.py`, `app/frontend/src/App.tsx`, layouts):
only ADD small things, with the Edit tool, re-reading the file immediately before editing, because teammates work at the
same time. Never rewrite a shared file.

## Source of truth, in order
1. `reference/SRS_text_v1.1.txt` (SRS v1.1; the v1.0 files are history)
2. `sprint/planning/sprint2/CR-01-tutor-signup.md`, `sprint-backlog.md`, `calendar.md`, `acceptance-criteria.md`
3. `docs/api-contract.md`
4. `reference/Wireframes_text.txt`

## Where Sprint 2 files go (never overwrite Sprint 1 files under `sprint/standups`, `worklogs`, `state`, `reports`)
- Standup: `sprint/sprint2/standups/dayNN/<file name>.md`
- End-of-day note: `sprint/sprint2/worklogs/dayNN/<file name>.md`
- State: `sprint/sprint2/state/<file name>.json`

Formats are the Sprint 1 formats. State example (include only your own stories, with YOUR share of the points, see
`sprint/sprint2/backlog.json`):
`{"tasks": {"S2-05": {"status": "In Progress", "points_remaining": 5}}, "updated": "Day 1"}`
Status: To Do, In Progress, Blocked, In Review, Done. Done requires the Definition of Done including a second person's
written run, so on the day code is written the honest status is usually In Progress or In Review.

## Day 1 extra: sprint planning
Day 1 standup has no "Yesterday" (say what changed since Sprint 1). Add two lines to the standup:
`**Planning poker:**` for each of your stories, your estimate against the draft points (agree or push back, with a reason);
`**Concern:**` the one thing you would raise at planning. Be honest about the capacity warning in the backlog.

## Rules that matter this sprint
- Everything left in the product backlog is Sprint 2. Nothing is deferred; a Day 1 agent still does only Day 1 work.
- Do not `git commit`, `git push` or discard any change in the repository. The working tree already holds uncommitted work.
- Social media: never open, fetch or contact any social site. Shell commands containing a social site's web address
  are blocked by the owner's guard. A LinkedIn profile address may appear as plain text in project files, written ONLY
  with the Write or Edit tool; never put it in a shell command, never build it from pieces to get past the guard. Use
  obviously made-up handles in tests and seed data (`example-...`).
- Run tests with your own temporary database and outbox if you run servers; use non-default ports; stop what you start.
- Temporary files (clean-copy checks, scratch databases) go in the session scratchpad given in your instructions.
