# Scope change, Day 4 (Fri 6 Nov 2026), Product Owner: Qurat ul Ain

## Why I added stretch stories
- The team finished the Day 1-3 plan faster than the burndown (S1-01..08, S1-12 done or in review). The Pacing rule says we do not
  pull Sprint 2 work, so the extra capacity has to go to things that make Sprint 1 itself stronger.
- The real bottleneck is review, and the reviews found real problems. Those findings should become tracked, estimated work, not
  loose notes in worklogs. That is S1-16 (security findings from Abdul Rehman Javaid's review of S1-05/06) and S1-19 (the stale `tutomax.db` and
  port clashes that cost three of us time on Day 3).
- S1-18 (browser tests, accessibility, mobile pass) covers NFR-1 and the Definition of Done line "reviewed against its
  wireframe", which so far was only checked by hand.
- S1-17 (attendance entry) is the only new feature. It stays inside the Tutor portal, uses the same endpoint style as S1-13, and
  screens 35-37 are already in the wireframes. It is a natural extension of the teacher dashboard and is FR-3.1/3.3. Total goes
  from 80 to 103 points.

| ID | Why now | Owner |
|---|---|---|
| S1-16 | Real findings (OTP user enumeration, per-account DoS, 500 on concurrent accept, is_active on verify, session revocation after reset) | Javeria, Abdul Rehman Javaid reviews |
| S1-17 | Natural next step after S1-13/S1-14, wireframes exist | Qurat ul Ain |
| S1-18 | NFR-1, accessibility, no automated frontend tests yet | Maneeha |
| S1-19 | Day 3 impediment hit three people | Abdul Rehman Javaid |

## What I refused (and why)
- **Grade entry (screens 38-40, FR-3.4/3.5):** Sprint 2 scope, needs a term model and decisions we have not made. The pacing
  rule forbids silently pulling future work, so no.
- **Student/Parent and Admin dashboards, PWA, payments:** Sprint 2 by the backlog.
- **Email notifications to parents on absence:** later (notifications are a separate backlog item).
- **Real Brevo email sending:** stays a stub, no external accounts in this sprint.
- **Editing or cancelling sessions from the tutor UI:** not a Sprint 1 tutor feature in the SRS, and it needs admin rules.
- **Moving to PostgreSQL now:** S1-19 only documents or automates the dev DB reset path.

## Updated acceptance criteria for S1-17 (attendance entry, screens 35, 36, 37)
1. Given I am a Tutor opening one of my sessions, When I tap "Take Attendance", Then I see the students whose enrollment is
   Active on the session date, each defaulting to Present with a Present/Absent toggle (screen 35). Ended and Upcoming
   enrollments are not listed.
2. Given I have set the marks, When I press "Submit Attendance", Then one record per student is saved for that session, I see
   "Attendance saved" and the confirmation with the Present and Absent counts (screen 36).
3. Given attendance already exists for that session, When I open it again, Then I see the saved marks and can change them; a
   resubmit updates the records (never creates duplicates).
4. Given a session of a class I am not assigned to (same academy), When I open its attendance or call the API, Then I get 403
   and the screen 37 text "You're not assigned to this class." with a "Back to My Schedule" link. A session in another academy
   or a missing id gives 404 (existence not leaked), like S1-13.
5. Given a cancelled session or an inactive class, When I try to submit, Then it is refused with a clear message (422
   `session_cancelled` / `class_inactive`) and nothing is stored.
6. Given a student who is not on that session's roster, When a request names them, Then the whole request is rejected (422)
   and nothing is stored. Attendance for a future session date is refused (422).
7. Given an idle-expired cookie, Then 401 `session_expired`; given a student or admin role, Then 403 on the attendance endpoints.
8. Each attendance row stores who marked it and when. Tests cover every scenario above, `npm run build` passes, and the UI
   works at 360px width.
