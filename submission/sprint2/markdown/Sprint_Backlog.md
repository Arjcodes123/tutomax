# Sprint 2 backlog (Deadline 2: Sun 6 Dec 2026)

**Rule for this sprint (team decision, 26 Nov): everything left in the product backlog is Sprint 2.** There is no stretch list,
no cut line and nothing deferred. 26 stories, **188 points**, all committed. Points were 179 at planning; the Planning Poker outcome of 27 Nov added 9 (see `sprint/sprint2/reports/sprint-planning-meeting.md`).

**Sprint goal:** finish the product described in SRS v1.1: a new academy can be set up with no seed data, tutors join by
sign-up or invitation, the admin runs classes and fees, students and parents see their data and pay in test mode,
and notifications, reports, the audit trail and deployment are in place.

**Capacity warning.** Sprint 1 accepted 98 points in 10 working days (9.8 a day). This sprint has 188 points in 8 working days,
23.5 a day, 2.4 times the earlier pace. The full scope is committed knowingly.
Report honestly in the burndown; do not mark anything Done that is not.

| ID | Story | Owners (points) | Pts | Cum. | Days | Depends on | SRS / screens |
|---|---|---|---|---|---|---|---|
| S2-01 | Sprint 1 close-out: Swagger dry run, README followed on a clean copy by a second person | Abdul Rehman Javaid 1, Javeria 1 | 2 | 2 | 1 | none | S1-15 |
| S2-02 | client.ts fixes (403 account_disabled mid-session, 422 text, fetch timeout, Retry-After fallback) and 360 px check of auth pages | Maneeha 3 | 3 | 5 | 2 | none | NFR-1 |
| S2-03 | CR-01 paperwork: SRS v1.1, acceptance criteria, User Manual sections for sign-up and approval | Qurat ul Ain 3 | 3 | 8 | 1 | none | FR-1.3, FR-1.8 to FR-1.12 |
| S2-04 | Platform Admin: setup command, onboard academy (name, currency, tax rate, generated academy code) with first Academy Admin invite, list, suspend | Abdul Rehman Javaid 8 | 8 | 16 | 1-3 | none | FR-8.1, FR-1.8; screens 55, 56, 58 |
| S2-05 | Tutor sign-up API: academy code check, LinkedIn profile, OTP, pending state, no academy details before approval, no enumeration, rate limit; LinkedIn profile on tutor invitation acceptance | Javeria 8 | 8 | 24 | 1-3 | S2-04 model fields | FR-1.9, 1.10, 1.12, NFR-14 |
| S2-06 | Sign-up page, Waiting for approval page, login link, LinkedIn profile field on Accept invitation | Maneeha 5 | 5 | 29 | 1-3 | S2-05 contract | FR-1.9, 1.10, 1.12 |
| S2-07 | Join requests: list, approve, reject (API) and admin page with academy code and Regenerate | Javeria 3, Maneeha 2 | 5 | 34 | 3-4 | S2-05, S2-10 | FR-1.11, 1.12 |
| S2-08 | Admin invite users screen with pending invites and resend; link a student to a class and a parent to a child | Maneeha 5, Javeria 3 | 8 | 42 | 3-5 | S2-10 | FR-1.3, 1.4; screens 09 to 11 |
| S2-09 | Admin classes: add, edit, deactivate; tutor subjects and assignment; weekly schedule; enroll and transfer (also to another academy) with dates | Qurat ul Ain 8, Abdul Rehman Javaid 7 | 15 | 57 | 2-5 | S2-10 | FR-2.1 to 2.8; screens 12 to 21 |
| S2-10 | Admin portal shell (menu, routes), dashboard tiles, new-academy empty state | Qurat ul Ain 3 | 3 | 60 | 1-2 | none | FR-1.6; screens 09, 10 |
| S2-11 | Student dashboard: attendance history by term, grades, upcoming classes, amount owed, ended enrollments read-only | Qurat ul Ain 5, Maneeha 3 | 8 | 68 | 5-6 | S2-09, S2-18 | FR-5.2, 5.4, 5.5; screens 43, 44, 46, 47 |
| S2-12 | Reports: attendance, grades and revenue; monthly, quarterly, custom; student, class, academy; export as CSV and PDF | Qurat ul Ain 8, Abdul Rehman Javaid 5 | 13 | 81 | 5-7 | S2-09, S2-14, S2-18 | FR-7.1 to 7.4; screens 27, 28, 31 |
| S2-13 | PWA: manifest, icons, service worker for the app shell, installable (no offline data) | Maneeha 4 | 4 | 85 | 7 | pages exist | NFR-1 |
| S2-14 | Fee structures, scheduled invoice generation without duplicates, tax on the invoice total, paid/unpaid/overdue; billing package | Javeria 6, Abdul Rehman Javaid 5 | 11 | 96 | 3-5 | S2-09 | FR-4.1 to 4.3, 4.7, NFR-7; screens 22 to 25 |
| S2-15 | Pay an invoice in test mode behind a PaymentGateway interface (FakeGateway first, then a real sandbox), failure and retry | Javeria 12 | 12 | 108 | 5-7 | S2-14 | FR-4.4 to 4.6, 5.3, NFR-12; screens 48 to 51 |
| S2-16 | PostgreSQL and Alembic migrations | Abdul Rehman Javaid 8 | 8 | 116 | 2-4 | none | NFR-8, NFR-9 |
| S2-17 | Parent dashboard: each linked child, with a child selector | Maneeha 5 | 5 | 121 | 6-7 | S2-08 links, S2-11 | FR-5.1, 5.4 |
| S2-18 | Grades: term model, tutor grade entry with score range check, history for tutor, admin, student and parent | Abdul Rehman Javaid 3, Qurat ul Ain 5, Maneeha 3 | 11 | 132 | 3-5 | S2-09 | FR-3.2 to 3.5; screens 38 to 40 |
| S2-19 | Notifications: attendance alerts, fee reminders, report-ready; email plus a second channel; delivery status, retry, admin view | Javeria 10, Maneeha 3 | 13 | 145 | 5-7 | S2-14, S2-20 | FR-6.1 to 6.5, NFR-6 |
| S2-20 | Real email through Brevo with a verified sender; failure handling at invite, OTP and reset | Javeria 5 | 5 | 150 | 2 | a Brevo account (owner) | FR-6.4, NFR-6 |
| S2-21 | Audit trail for fee structure and academy setting changes, with search | Abdul Rehman Javaid 5, Maneeha 2 | 7 | 157 | 6-7 | S2-04, S2-14 | FR-8.3, 8.4, NFR-11; UC-9 |
| S2-22 | Platform Admin: users across academies and system health view | Abdul Rehman Javaid 3, Maneeha 2 | 5 | 162 | 6 | S2-04 | FR-8.1, 8.2 |
| S2-23 | Hardening: persistent lockout and rate limits, forgot-password timing, academy time zone, two-tab attendance, deactivated students | Abdul Rehman Javaid 5, Javeria 2 | 7 | 169 | 7 | S2-16 | NFR-4, 5, 13 |
| S2-24 | Quality: accessibility, contrast, keyboard, real phone check, Playwright browser tests | Maneeha 5, Qurat ul Ain 3 | 8 | 177 | 7-8 | pages exist | NFR-1, 2 |
| S2-25 | Deployment with HTTPS, production settings and launch checklist | Abdul Rehman Javaid 5 | 5 | 182 | 7-8 | S2-16 | NFR-3 |
| S2-26 | Sprint 2 submission: user manual, test cases, test results, final records | Qurat ul Ain 3, Abdul Rehman Javaid 1, Javeria 1, Maneeha 1 | 6 | 188 | 8 | all | course deliverables |

## Load per person
| Person | Points |
|---|---|
| Abdul Rehman Javaid | 56 |
| Javeria | 51 |
| Maneeha | 43 |
| Qurat ul Ain | 38 |
| **Total** | **188** |

## Order if time runs short (for sequencing only; nothing is removed)
1. S2-03 to S2-10: without them nobody can get into the system.
2. S2-14, S2-15, S2-18, S2-11, S2-12: the named Deadline 2 features and the data they need.
3. Everything else.

## Needs the owner (outside the code)
Brevo account and verified sender (S2-20), choice and keys of a payment sandbox (S2-15), second messaging channel (S2-19),
hosting for deployment (S2-25), a real phone for S2-24. Until then those stories use fakes and cannot be marked Done.

# Sprint 2 burndown (story points remaining)

| Day | Date | Ideal | Actual |
|---|---|---|---|
| 0 | start | 188.0 | 188 |
| 1 | Thu 26 Nov | 164.5 | 163 |
| 2 | Fri 27 Nov | 141.0 | 148 |
| 3 | Mon 30 Nov | 117.5 | 130 |
| 4 | Tue 1 Dec | 94.0 |  |
| 5 | Wed 2 Dec | 70.5 |  |
| 6 | Thu 3 Dec | 47.0 |  |
| 7 | Fri 4 Dec | 23.5 |  |
| 8 | Sat 5 Dec | 0.0 |  |

Scope note: Day 1 was recorded against 179 points. On Day 2 Planning Poker raised the total to 188 (+9, see the sprint planning record). The ideal line uses the current total.

## Sprint 2 board after Day 3 (Mon 30 Nov)

## To Do (13)

- S2-08 (Maneeha, Javeria, 8p, 8 left)
- S2-11 (Qurat ul Ain, Maneeha, 8p, 8 left)
- S2-12 (Qurat ul Ain, Abdul Rehman Javaid, 13p, 13 left)
- S2-13 (Maneeha, 4p, 4 left)
- S2-15 (Javeria, 12p, 12 left)
- S2-17 (Maneeha, 5p, 5 left)
- S2-19 (Javeria, Maneeha, 13p, 13 left)
- S2-21 (Abdul Rehman Javaid, Maneeha, 7p, 7 left)
- S2-22 (Abdul Rehman Javaid, Maneeha, 5p, 5 left)
- S2-23 (Abdul Rehman Javaid, Javeria, 7p, 7 left)
- S2-24 (Maneeha, Qurat ul Ain, 8p, 8 left)
- S2-25 (Abdul Rehman Javaid, 5p, 5 left)
- S2-26 (Qurat ul Ain, Abdul Rehman Javaid, Javeria, Maneeha, 6p, 6 left)

## In Progress (3)

- S2-09 (Qurat ul Ain, Abdul Rehman Javaid, 15p, 6 left)
- S2-14 (Javeria, Abdul Rehman Javaid, 11p, 4 left)
- S2-18 (Abdul Rehman Javaid, Qurat ul Ain, Maneeha, 11p, 9 left)

## Blocked (2)

- S2-16 (Abdul Rehman Javaid, 8p, 4 left)
- S2-20 (Javeria, 5p, 2 left)

## In Review (2)

- S2-01 (Abdul Rehman Javaid, Javeria, 2p, 2 left)
- S2-07 (Javeria, Maneeha, 5p, 2 left)

## Done (6)

- S2-02 (Maneeha, 3p, 0 left)
- S2-03 (Qurat ul Ain, 3p, 0 left)
- S2-04 (Abdul Rehman Javaid, 8p, 0 left)
- S2-05 (Javeria, 8p, 0 left)
- S2-06 (Maneeha, 5p, 0 left)
- S2-10 (Qurat ul Ain, 3p, 0 left)
