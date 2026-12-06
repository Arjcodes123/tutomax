# Sprint 2 backlog, final state (Deadline 2: Sun 6 Dec 2026)

**Rule for this sprint (team decision, 26 Nov): everything left in the product backlog is Sprint 2.** There is no stretch list,
no cut line and nothing deferred. 26 stories, **188 points**, all committed. Points were 179 at planning; the Planning Poker outcome of 27 Nov added 9 (see `sprint/sprint2/reports/sprint-planning-meeting.md`).

**Sprint goal:** finish the product described in SRS v1.1: a new academy can be set up with no seed data, tutors join by
sign-up or invitation, the admin runs classes and fees, students and parents see their data and pay in test mode,
and notifications, reports, the audit trail and deployment are in place.

**Capacity warning.** Sprint 1 accepted 98 points in 10 working days (9.8 a day). This sprint has 188 points in 8 working days,
23.5 a day, 2.4 times the earlier pace. The full scope is committed knowingly.
Report honestly in the burndown; do not mark anything Done that is not.

## Final status of every story (Day 8, end of the day, pass 5)
Status is the one in the owners' state files (the worst status of the story's shares). "Accepted" is the Product Owner's decision in `sprint/sprint2/reports/po-acceptance-1.md` to `po-acceptance-5.md`: only after a second person has run the story and written it down. An owner's file may still say In Review for an accepted story; the owner sets Done after reading pass 5.

| ID | Story | Owners (points) | Pts | Final status | Points left | Accepted | Note |
|---|---|---|---|---|---|---|---|
| S2-01 | Sprint 1 close-out: Swagger dry run, README followed on a clean copy by a second person | Abdul Rehman Javaid 1, Javeria 1 | 2 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-02 | client.ts fixes (403 account_disabled mid-session, 422 text, fetch timeout, Retry-After fallback) and 360 px check of auth pages | Maneeha 3 | 3 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-03 | CR-01 paperwork: SRS v1.1, acceptance criteria, User Manual sections for sign-up and approval | Qurat ul Ain 3 | 3 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-04 | Platform Admin: setup command, onboard academy (name, currency, tax rate, generated academy code) with first Academy Admin invite, list, suspend | Abdul Rehman Javaid 8 | 8 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-05 | Tutor sign-up API: academy code check, LinkedIn profile, OTP, pending state, no academy details before approval, no enumeration, rate limit; LinkedIn profile on tutor invitation acceptance | Javeria 8 | 8 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-06 | Sign-up page, Waiting for approval page, login link, LinkedIn profile field on Accept invitation | Maneeha 5 | 5 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-07 | Join requests: list, approve, reject (API) and admin page with academy code and Regenerate | Javeria 3, Maneeha 2 | 5 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-08 | Admin invite users screen with pending invites and resend; link a student to a class and a parent to a child | Maneeha 5, Javeria 3 | 8 | Done | 0 | Yes | Accepted in full (parent link screen built and run) |
| S2-09 | Admin classes: add, edit, deactivate; tutor subjects and assignment; weekly schedule; enroll and transfer (also to another academy) with dates | Qurat ul Ain 8, Abdul Rehman Javaid 7 | 15 | Done | 0 | Yes | Accepted in reduced scope (pass 5): move to another academy replaced by leave and re-invite |
| S2-10 | Admin portal shell (menu, routes), dashboard tiles, new-academy empty state | Qurat ul Ain 3 | 3 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-11 | Student dashboard: attendance history by term, grades, upcoming classes, amount owed, ended enrollments read-only | Qurat ul Ain 5, Maneeha 3 | 8 | Done | 0 | Yes | Accepted in reduced scope (pass 3) |
| S2-12 | Reports: attendance, grades and revenue; monthly, quarterly, custom; student, class, academy; export as CSV and PDF | Qurat ul Ain 8, Abdul Rehman Javaid 5 | 13 | Done | 0 | Yes | Accepted in reduced scope (pass 3): no PDF, grade trends or charts |
| S2-13 | PWA: manifest, icons, service worker for the app shell, installable (no offline data) | Maneeha 4 | 4 | Done | 0 | Yes | Accepted in reduced scope (pass 4): not on a real phone |
| S2-14 | Fee structures, scheduled invoice generation without duplicates, tax on the invoice total, paid/unpaid/overdue; billing package | Javeria 6, Abdul Rehman Javaid 5 | 11 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-15 | Pay an invoice in test mode behind a PaymentGateway interface (FakeGateway first, then a real sandbox), failure and retry | Javeria 12 | 12 | Done | 0 | Yes | Accepted (pass 1 or 2) |
| S2-16 | PostgreSQL and Alembic migrations | Abdul Rehman Javaid 8 | 8 | Blocked | 3 | No | Not accepted: needs a real PostgreSQL server (owner) |
| S2-17 | Parent dashboard: each linked child, with a child selector | Maneeha 5 | 5 | Done | 0 | Yes | Accepted in reduced scope (pass 4) |
| S2-18 | Grades: term model, tutor grade entry with score range check, history for tutor, admin, student and parent | Abdul Rehman Javaid 3, Qurat ul Ain 5, Maneeha 3 | 11 | Done | 0 | Yes | Accepted in reduced scope (pass 5): no grade trends report |
| S2-19 | Notifications: attendance alerts, fee reminders, report-ready; email plus a second channel; delivery status, retry, admin view | Javeria 10, Maneeha 3 | 13 | Done | 0 | Yes | Accepted (pass 2, reduced; Day 8 additions run) |
| S2-20 | Real email through Brevo with a verified sender; failure handling at invite, OTP and reset | Javeria 5 | 5 | Blocked | 2 | No | Not accepted: needs a real Brevo key and verified sender (owner) |
| S2-21 | Audit trail for fee structure and academy setting changes, with search | Abdul Rehman Javaid 5, Maneeha 2 | 7 | Done | 0 | Yes | Accepted (pass 4) |
| S2-22 | Platform Admin: users across academies and system health view | Abdul Rehman Javaid 3, Maneeha 2 | 5 | Done | 0 | Yes | Accepted in reduced scope (pass 4): no user detail screen |
| S2-23 | Hardening: persistent lockout and rate limits, forgot-password timing, academy time zone, two-tab attendance, deactivated students | Abdul Rehman Javaid 5, Javeria 2 | 7 | In Progress | 2 | No | Not accepted: several parts have only their author's run |
| S2-24 | Quality: accessibility, contrast, keyboard, real phone check, Playwright browser tests | Maneeha 5, Qurat ul Ain 3 | 8 | In Progress | 3 | No | Not accepted: keyboard walk and conformance by author only; no real phone |
| S2-25 | Deployment with HTTPS, production settings and launch checklist | Abdul Rehman Javaid 5 | 5 | In Review | 1 | No | Not accepted: never deployed; no HTTPS host, Docker or console prompt run |
| S2-26 | Sprint 2 submission: user manual, test cases, test results, final records | Qurat ul Ain 3, Abdul Rehman Javaid 1, Javeria 1, Maneeha 1 | 6 | To Do | 4 | No | Not accepted: Word files of the Sprint 2 documents not made |

**Count by status:** Done 20, In Review 1, In Progress 3, Blocked 2 (of 26). A story is Done here only when the Product Owner accepted it on a second person's written run. **Points left** across all owners: 15 of 188 (S2-16, S2-20, S2-23, S2-24, S2-25, S2-26).

## Final acceptance table
| Pass | When | Newly accepted | Total accepted |
|---|---|---|---|
| 1 | Day 6 | 11 stories (list in `po-acceptance-1.md`) | 11 stories, 68 of 188 |
| 2 | Day 7 | S2-19 (13) | 12 stories, 81 of 188 |
| 3 | Day 8, round 1 | S2-11 (8), S2-12 (13) | 14 stories, 102 of 188 |
| 4 | Day 8, round 2 | S2-13 (4), S2-17 (5), S2-21 (7), S2-22 (5) | 18 stories, 123 of 188 |
| 5 | Day 8, final | S2-18 (11), S2-09 (15) | **20 stories, 149 of 188** |

**Not accepted (39 points):** S2-16 (8), S2-20 (5), S2-23 (7), S2-24 (8), S2-25 (5), S2-26 (6).
- S2-16 needs a real PostgreSQL server; S2-20 needs a real Brevo key and verified sender; S2-25 needs a host with HTTPS and Docker. All three are the owner's.
- S2-23, S2-24 and S2-26 lack second-person runs of some parts or unfinished documents (see the notes).
"Reduced scope" means accepted for what was built and run; the missing parts are in the note and in the User Manual section 13.

## Load per person (planning)
| Person | Points |
|---|---|
| Abdul Rehman Javaid | 56 |
| Javeria | 51 |
| Maneeha | 43 |
| Qurat ul Ain | 38 |
| **Total** | **188** |

## Burndown (story points remaining)
| Day | Date | Ideal | Actual |
|---|---|---|---|
| 0 | start | 188.0 | 188 |
| 1 | Thu 26 Nov | 164.5 | 163 |
| 2 | Fri 27 Nov | 141.0 | 148 |
| 3 | Mon 30 Nov | 117.5 | 130 |
| 4 to 7 | see `sprint/sprint2/reports/burndown.md` | | |
| 8 | Sat 5 Dec | 0.0 | 25 (owners' own remaining estimates) |

Scope note: Day 1 was recorded against 179 points; Planning Poker raised it to 188. On Day 5 the owner cut 26 points and on Day 8 put them back. The sprint ended with 25 points of effort left and 39 points not accepted.

## Needs the owner (outside the code)
Brevo account and verified sender (S2-20), PostgreSQL server (S2-16), hosting with HTTPS and Docker (S2-25), a real phone (S2-13, S2-24), Paddle sandbox keys (the payment gateway is the test one).
