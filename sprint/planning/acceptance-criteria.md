# Sprint 1 acceptance criteria (Given / When / Then)

Product Owner: Qurat ul Ain. Written Day 1 (Tue 3 Nov 2026). A story is accepted only when every scenario below passes.
No self-registration exists anywhere (FR-1.3). Wrong-password text must match the wireframe exactly (screen 02).

## S1-01 Repo skeleton
- Given a fresh clone, When I follow the run commands, Then the backend starts and `pytest` runs.
- Given no `.env`, When the app starts, Then it uses safe dev defaults and no secret appears in the repo.

## S1-02 DB models
- Given an empty database, When tables are created, Then Academy, User, Invitation, OtpCode, PasswordResetToken and session settings exist.
- Given a User row, When it is stored, Then it has a role (one of 5), `academy_id` (null only for Platform Admin) and a hashed password.
- Given the schema, Then there are no SQLite-only features, so it can move to PostgreSQL.

## S1-03 Auth API
- Given a valid email and password, When I POST login, Then I get an HttpOnly cookie and my role.
- Given a wrong password, When I log in, Then I get 401 with the exact wireframe error text and no hint whether the email exists.
- Given I am logged in, When I call `/me`, Then I get my profile; When I log out, Then the cookie is cleared and `/me` returns 401.
- Given a session idle longer than the configured timeout, When I call any endpoint, Then I get "session expired".
- Given a Tutor, When they call an Admin-only endpoint, Then they get 403.
- Given any stored user, Then the password hash is argon2.

## S1-04 API contract
- Given the contract doc, When Maneeha builds a page, Then every endpoint lists method, path, request, response and error shapes.

## S1-05 Invitation and accept-invite
- Given I am an Academy Admin, When I invite a name, email and role, Then an invitation is created for my academy and that role.
- Given a valid invite link, When the invitee sets a valid password, Then the account is created under that academy and role.
- Given an expired or already used link, When it is opened, Then it is rejected and the admin can resend.
- Given the activation form, Then the invitee cannot choose academy or role.

## S1-06 OTP
- Given a new account, When the password is set, Then a 6 digit OTP is written to the outbox.
- Given the right OTP in time, When it is submitted, Then the email is verified.
- Given a wrong or expired OTP, When it is submitted, Then verification fails with a clear message.
- Given too many resends, When I resend again, Then I am refused until the limit window passes.

## S1-07 Forgot and reset password
- Given a registered email, When I request a reset, Then a reset link is written to the outbox.
- Given an unknown email, When I request a reset, Then the response is identical (no account leak).
- Given a token older than 24 hours or already used, When I use it, Then it is rejected and the expired screen shows.
- Given a valid token and a valid new password, When I submit, Then I can log in with the new password and not the old.

## S1-08 Email service
- Given the console backend, When any email is sent, Then a JSON file appears in `app/backend/outbox/` with recipient, subject and body.
- Given a Brevo adapter stub, Then switching backends needs no change in callers.

## S1-09 Frontend shell
- Given I am logged out, When I open a protected route, Then I go to login.
- Given `npm run build`, Then it passes with no errors.
- Given the browser storage, Then no token is kept there (cookie only).

## S1-10 Login and error pages
- Given the login page, When I enter wrong credentials, Then I see the wireframe error text.
- Given an expired session, Then the session expired page shows. Given a forbidden route, Then access denied shows.

## S1-11 Invite, OTP, forgot, reset pages
- Given an invite link, When I complete password and OTP, Then I land on my role's dashboard (a Tutor lands on the teacher dashboard).
- Given an expired or used invite or reset link, Then the matching expired screen shows.
- Given the OTP page, Then resend shows a visible countdown.

## S1-12 Class, Session, Enrollment models and seed data
- Given an empty database, When I run the seed script, Then a demo academy, a second academy, tutors, at least 8 students, classes, sessions for the current week and enrollments exist.
- Given I run the seed twice, Then no duplicates appear (idempotent).
- Given a class, Then it belongs to one academy and one tutor of that same academy.
- Given enrollments, Then one has already ended and one starts partway through the term.
- Given seeded users, Then passwords are hashed and none are printed.

## S1-13 Tutor API
- Given a logged in Tutor, When I request my week schedule, Then I see only sessions of my own classes, ordered by time.
- Given a session of my class, When I open its detail, Then I see the roster with each student's enrollment status.
- Given a session of another tutor's class in my academy, When I open it, Then I get 403.
- Given a session in another academy, When I open it, Then I get 403 or 404 and learn nothing about it.
- Given a non-tutor role, When they call a tutor endpoint, Then they get 403. Given no cookie, Then 401.
- Given the dashboard summary, Then it shows today's sessions, active classes and active students.
- Every endpoint has a test that proves its 403 case.

## S1-14 Teacher dashboard UI
- Given I am a Tutor, When I open My Schedule, Then I see Mon to Fri with my sessions (screen 33).
- Given I click a session, Then I see the roster with Active or Ended status and a Take Attendance button (screen 34).
- Given a phone width, Then the week becomes a stacked list (screen 41).
- Given no sessions or a failed load, Then an empty or error state shows, never a blank page.

## S1-15 End-to-end and docs
- Given the README, When a new teammate follows it, Then backend, frontend and tests all run.
- Given the demo script, When we walk it, Then invite, activate, OTP, login, dashboard, logout, forgot and reset all work.
