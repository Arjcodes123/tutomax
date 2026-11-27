# Tutomax: Trello Board (Sprint 1, updated at the Sprint Review)

**Board link:** https://trello.com/b/DCjMQa1x

Lists, left to right: **Product Backlog | Sprint 1 Backlog | In Progress | Blocked | In Review | Done**.
Labels: one per person (Abdul Rehman Javaid, Javeria, Maneeha, Qurat ul Ain), `Core` and `Stretch`, `Sprint2`.

State of the board on Sat 14 Nov 2026:

| List | Cards |
|---|---|
| Product Backlog | Close S1-15 checks and fresh-clone verification; Parked client.ts fixes (403 account_disabled, 422 text, timeout, Retry-After); PostgreSQL and Alembic migrations; Admin invite UI and resend; Admin class, schedule and enrollment management; Fee structure and invoice model; Student dashboard; Attendance report (View reports); Payment integration (test mode); PWA; Admin dashboard summary tiles |
| Sprint 1 Backlog / In Progress / Blocked / In Review | (empty) |
| Done | all 19 Sprint 1 stories, S1-01 to S1-19 (103 points) |

## Live board as updated on 15 and 16 Nov 2026 (https://trello.com/b/DCjMQa1x)

| List | Cards |
|---|---|
| Info | Instructions, Team and Roles, Definition of Done (checklist of 7 items, all ticked) and Links (repository, Brevo, Paddle). All four rewritten for Tutomax; content from the earlier, unrelated product plan was removed. |
| Backlog | 9 epic cards, "EPIC 1" to "EPIC 9", one per SRS area: Account and Role Based Access, Academy/Tutor/Class Management, Attendance and Grading, Billing/Invoices/Payment Gateway, Parent and Student Portal, Notifications, Reporting and Analytics, Platform Admin Panel and Audit Trail, Deployment and Launch Checklist. Each has FR references and a status line. Plus 11 Sprint 2 candidate stories (titles start with "S2"). |
| This Sprint | 1 summary card: "SPRINT 1 (Tue 3 - Sat 14 Nov 2026): COMPLETE, 103 of 103 points accepted", with goal, result, test counts, repository link, label key and a "Sprint 1 events" checklist (7 of 7 ticked) |
| In Progress | empty |
| In Review and Testing | empty |
| Done | the 19 Sprint 1 stories S1-01 to S1-19. Each has a description (what, owner, SRS references, wireframes, "done when" evidence), a start and due date taken from the sprint records, labels, and is marked complete. |

Labels used: **Milestone** (every Sprint 1 story), **Technical Lead** (Abdul Rehman Javaid), **Integrations Lead** (Javeria),
**Frontend and UX Lead** (Maneeha), **Product Owner** (Qurat ul Ain) and **Stretch** (S1-16 to S1-19, added on Day 4).

Start and due dates on the story cards (for example S1-01 3 Nov to 3 Nov, S1-03 4 Nov to 5 Nov, S1-17 9 Nov to 14 Nov) are the
days the work was started and finished according to the sprint records (`sprint/worklogs`, `sprint/reports`).

Notes:
- The cards were edited on 15 and 16 Nov 2026, so Trello's activity log shows those dates, not the sprint days. The
  day-by-day record of the sprint is in `3_Daily_Scrum_Meeting_Minutes.docx`.
- The nine Backlog cards and the four Info cards were reused (not deleted), so they keep their original creation date of 20 Sep 2026.
- A few old role labels from the earlier board (for example "SEO and Content Lead") may still be attached to some epic cards.

## Importing the same cards elsewhere (optional)

1. Create a board named `Tutomax` and the six lists above.
2. Import `Trello_Import.csv` (Trello: board menu > Import data > CSV; columns Card Name, Card Description, List, Labels, Due Date, Checklist). If your plan has no CSV import, add the cards by hand from the table below.
3. Take a screenshot of the finished board for the submission and add the board link above.

## Cards

| List | Card | Owner |
|---|---|---|
| Done | S1-01 Repo skeleton, backend app factory, config, run/test commands (3 pts) | Abdul Rehman Javaid |
| Done | S1-02 DB models: Academy, User (5 roles), Invitation, OtpCode, PasswordResetToken, SessionSetting (5 pts) | Abdul Rehman Javaid |
| Done | S1-03 Auth API: login, logout, /me, JWT HttpOnly cookie, argon2, RBAC, inactivity timeout (8 pts) | Abdul Rehman Javaid |
| Done | S1-04 API contract document (docs/api-contract.md) (2 pts) | Abdul Rehman Javaid |
| Done | S1-05 Invitation create (admin) and accept-invite signup API (5 pts) | Javeria |
| Done | S1-06 OTP: generate, email, verify, resend limits, expiry (5 pts) | Javeria |
| Done | S1-07 Forgot and reset password API (24h expiry, one-time use) (5 pts) | Javeria |
| Done | S1-08 Email service abstraction (console/outbox backend, Brevo stub) (3 pts) | Javeria |
| Done | S1-09 Frontend shell: Vite, TypeScript, Tailwind, router, auth context, protected routes (5 pts) | Maneeha |
| Done | S1-10 Login, invalid credentials, session expired, access denied pages (5 pts) | Maneeha |
| Done | S1-11 Accept invitation, OTP, forgot, reset, expired-invite pages and flows (8 pts) | Maneeha |
| Done | S1-12 Class, Session, Enrollment models and seed data (5 pts) | Qurat ul Ain |
| Done | S1-13 Tutor API: schedule, session detail and roster, dashboard summary (8 pts) | Qurat ul Ain |
| Done | S1-14 Teacher dashboard UI: weekly schedule, session detail/roster, mobile view (8 pts) | Qurat ul Ain |
| Done | S1-15 End-to-end check of all flows, README run guide, demo script (5 pts) | Abdul Rehman Javaid (all) |
| Done | S1-16 Security hardening from peer review (session revocation, uniform OTP responses, IP limits) (5 pts) | Javeria |
| Done | S1-17 Tutor attendance entry: mark present/absent, confirmation, access denied (8 pts) | Qurat ul Ain |
| Done | S1-18 Auth browser/component tests, accessibility and mobile pass (5 pts) | Maneeha |
| Done | S1-19 Dev DB lifecycle: reset script, stale-DB detection, one-command dev start (5 pts) | Abdul Rehman Javaid |
| Product Backlog | Close S1-15 checks and fresh-clone verification (2 pts) | unassigned |
| Product Backlog | Parked client.ts fixes (403 account_disabled, 422 text, timeout, Retry-After) (3 pts) | unassigned |
| Product Backlog | PostgreSQL and Alembic migrations (8 pts) | unassigned |
| Product Backlog | Admin invite UI and resend (8 pts) | unassigned |
| Product Backlog | Admin class, schedule and enrollment management (13 pts) | unassigned |
| Product Backlog | Fee structure and invoice model (8 pts) | unassigned |
| Product Backlog | Student dashboard (8 pts) | unassigned |
| Product Backlog | Attendance report (View reports) (8 pts) | unassigned |
| Product Backlog | Payment integration (test mode) (12 pts) | unassigned |
| Product Backlog | PWA (4 pts) | unassigned |
| Product Backlog | Admin dashboard summary tiles (3 pts) | unassigned |
