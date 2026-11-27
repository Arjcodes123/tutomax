# Teacher side plan (S1-12, S1-13, S1-14), Qurat ul Ain, Day 1 draft

Depends on Abdul Rehman Javaid's S1-02 (Academy, User). Names follow the SRS data dictionary.

## Models (to be written as `app/backend/app/models/teaching.py` once S1-02 lands)
| Model | Fields | Notes |
|---|---|---|
| Class | id, academy_id (FK Academy), subject, code (e.g. MATH-101), tutor_user_id (FK User), schedule (weekly pattern as JSON text: list of {weekday, start, end}), room, start_date, end_date, is_active | FR-2.1, 2.3, 2.6. The tutor must belong to the same academy (checked in the seed, later in the admin API). |
| Session | id, class_id (FK Class), session_date, start_time, end_time, status (scheduled / cancelled) | One concrete occurrence generated from the schedule. Attendance hangs off it later. |
| Enrollment | id, class_id (FK Class), student_user_id (FK User), start_date, end_date (nullable) | FR-2.4, 2.5, 2.8. "Active" or "Ended" is derived from dates, not stored. Unique (class_id, student_user_id, start_date). |

Rules: academy scope comes through Class.academy_id (SRS 4.1), so Session and Enrollment have no academy column.
Plain SQLAlchemy 2 types only (Integer, String, Date, Time) so it moves to PostgreSQL later. Indexes on Class.tutor_user_id and Session.session_date.
Open questions for Abdul Rehman Javaid: Base class, id type (int vs UUID), `models/__init__.py` import convention.

## Seed plan (`app/backend/app/seed.py`, idempotent, run with `python -m app.seed`)
- Academy A "Bright Minds Academy" (demo): an admin, tutors Sana Rahim and Imran Qureshi, students Zain Malik, Ayesha Khan, Hamza Ali, Maryam Iqbal, Bilal Ahmed, Hira Noor, Usman Tariq, Fatima Zahra.
- Academy B "Northside Tutors": 1 tutor, 2 students, 1 class (proves cross-academy denial).
- Sana's classes: Math 101 (Mon/Tue/Thu 09:00), Chem 2 (Tue/Wed 11:00), Physics 7 (Wed/Fri 14:00). Imran: English 5 (Mon/Thu 10:00).
- Sessions generated for the current and next week relative to today, so the demo always has data.
- Enrollments: mostly active; one ended last week (Hira in Chem 2); one starting next week (Fatima in Math 101) for the partway-through-term case (FR-2.5).
- Passwords: one dev password from config or env, hashed with Abdul Rehman Javaid's hasher, never printed.

## S1-13 endpoint thinking (CORRECTED Day 5: the real prefix is `/api/tutor`, the summary route is `/api/tutor/dashboard`; see contract section 6. This was the original plan text)
(under `/api/tutor`, tutor-only, academy-scoped)
- `GET /api/tutor/schedule?week_start=YYYY-MM-DD`: sessions of this tutor's classes for that week.
- `GET /api/tutor/sessions/{id}`: session plus roster. Class not mine: 403. Other academy: 404 so existence is not leaked (confirm with Abdul Rehman Javaid for the contract).
- `GET /api/tutor/dashboard`: today's sessions, active classes, active students, next session.
- Every query filters by `Class.tutor_user_id == current_user.id` and `Class.academy_id == current_user.academy_id`. Needs Abdul Rehman Javaid's RBAC dependency (something like `require_role("tutor")`); the shape of `current_user` is my open ask.

## S1-14 UI plan (`app/frontend/src/teacher/`). Routes in the app are `/teacher/dashboard` and `/teacher/sessions/:id` (the wireframe URLs `/tutor/schedule` are not used).
- Screen 33 weekly view: Mon to Fri columns, class cards (time, subject, room), "This Week" header with previous/next week.
- Screen 34 session detail: title like "Math 101 - Tue, 4 Nov, 9:00 AM", roster table (student, enrollment status badge), Take Attendance button (screen 35 = S1-17; disabled until the attendance UI lands).
- Screen 41 mobile: single column grouped by day, same data, breakpoint under 768px.
- Components: `TeacherLayout`, `SchedulePage`, `SessionDetailPage`, `WeekGrid`, `SessionCard`, `RosterTable`, `api.ts`. Uses Maneeha's shell, auth context and tokens; until S1-09 lands I build against `mocks/`.
- States: loading skeleton, empty ("No sessions this week"), error with retry, 403 goes to the Access Denied page (S1-10).
