## Qurat ul Ain, Day 2 (Wed 4 Nov 2026)
**Done:**
- S1-12 models: `app/backend/app/models/teacher_models.py` (Class, ClassSession on table `sessions`, Enrollment). Check constraints (end >= start, session end > start, status in scheduled/cancelled), unique keys (class code per academy, session slot, enrollment), indexes. Added only my import line and `__all__` entries to the shared `app/models/__init__.py`. Added a `name` column to Class (display name like "Math 101"; `subject` is "Mathematics") so the API matches the mocks.
- Seed: `app/backend/app/seed.py`, run with `python -m app.seed`. Idempotent. Bright Minds Academy (admin, tutors Sana and Imran, 8 students, 4 classes) and Northside Tutors (1 tutor, 2 students, Biology 9). Sessions for previous, current and next week. Hira's Chem 2 enrollment has ended, Fatima's Math 101 starts next week. Uses Abdul Rehman Javaid's `hash_password`; users are `email_verified=True`; password from `TUTOMAX_SEED_PASSWORD` or a dev default, never printed.
- S1-13 started and mostly working: `app/backend/app/teacher_api.py` with `GET /api/tutor/schedule`, `GET /api/tutor/sessions/{id}` (roster with Active/Ended/Upcoming), `GET /api/tutor/dashboard`. Tutor-only, filtered by the tutor's id and academy. Registered with 3 lines in `main.py`.
- Contract section 6 rewritten to v0.2 in `docs/api-contract.md` (changelog line added).
- Tests: `tests/test_teacher_models.py` (8), `tests/test_seed.py` (5), `tests/test_teacher_api.py` (11).
**Tests/verification:** `python -m pytest -q` in `app/backend`: 95 passed (whole suite, including the others' tests). Ran `python -m app.seed` twice against a scratch SQLite file: first run added 33 sessions, second added 0. Not yet run through the real login endpoint with a browser; tests set the session cookie directly.
**Problems hit:**
- First big shell heredoc died on quoting (same as the others), so I used the file editor.
- The simulated calendar says Tue 3 Nov, but the real 3 Nov 2026 is a Tuesday. The seed and API use real weekdays, so my first tests had the wrong day. I fixed the tests and the mocks still say week 2026-11-03; I will regenerate them from real data on Day 4. Weeks run Mon-Sun, so `week_start` is 2 Nov.
- Mid-run the suite once failed for a moment because Abdul Rehman Javaid was editing `user.py`, and one invites test failed once but passed on rerun. Not mine, not reproduced, worth Javeria watching.
- Left TODO: `next_session` ignores the time of day (it picks the first scheduled session on or after today).
**Blocked on:** None
**Asks (for teammates):**
- Maneeha: contract section 6 is the final shape for the teacher API; the API returns exactly the mock field names. Weeks are Mon-Sun, so the grid can show Mon-Fri and ignore weekend sessions.
- Abdul Rehman Javaid: please confirm you are fine with `app/teacher_api.py` plus my 3 lines in `main.py`.
- Abdul Rehman Javaid/Javeria: run `python -m app.seed` after login is live so we all have the same demo accounts (tutor `sana.rahim@brightminds.test`).
**Plan for tomorrow (Day 3, 50% capacity, lab test):** Finish S1-13 (a test for the idle timeout through the tutor routes, edge cases such as cancelled sessions and an inactive class), move it to In Review, and ask Abdul Rehman Javaid to review. If time remains, start the S1-14 scaffolding.
**Hours:** worked 4 of 4 planned
