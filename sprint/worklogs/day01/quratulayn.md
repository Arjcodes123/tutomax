## Qurat ul Ain, Day 1 (Tue 3 Nov 2026)
**Done:**
- `sprint/planning/acceptance-criteria.md`: Given/When/Then for all 15 Sprint 1 stories.
- `docs/teacher-models-and-dashboard-plan.md`: Class, Session, Enrollment design, seed plan, S1-13 endpoint thinking, S1-14 UI plan.
- Mock JSON in `app/frontend/src/teacher/mocks/`: `schedule.json`, `session-detail.json`, `summary.json`, `error-forbidden.json`.
- Standup `sprint/standups/day01/quratulayn.md`.
**Tests/verification:** Parsed all four mock files with Python `json`; all load fine. No code to test yet, S1-02 does not exist.
**Problems hit:** Wireframe 34 shows "Tue, Oct 27" but our sprint is in November, so the mocks use the week of 3 Nov. The SRS lists `schedule` on Class without a format; I chose a JSON weekly pattern plus generated Session rows, which needs a check with Abdul Rehman Javaid.
**Blocked on:** Abdul Rehman Javaid's S1-02 (Academy, User models) for real model code and the seed script. S1-12 stays In Progress (design only).
**Asks (for teammates):** Abdul Rehman Javaid: tell me the Base class, the id type (int or UUID), what `current_user` looks like in the RBAC dependency, and whether cross-academy access returns 403 or 404 (I suggest 404). Maneeha: look at the mock shapes and shout if you want different field names.
**Plan for tomorrow:** If S1-02 has landed, write the three models, the seed script and tests; otherwise keep to the plan and prepare test cases for S1-13.
**Hours:** worked 4 of 4 planned
