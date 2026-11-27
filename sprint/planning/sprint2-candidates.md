# Sprint 2 candidate list (Product Owner, started Day 8, FINALISED Day 10, Sat 14 Nov 2026)

Author: Qurat ul Ain. **This is a list for discussion, NOT a commitment. Day 10 adds section E, my recommended order; the team decides at Sprint 2 planning.** Sprint 2 planning happens after the Sprint 1 retrospective
(Day 10). Deadline 2 is 6 Dec per the backlog. Sizes are rough T-shirt sizes with a point guess, made before anyone on the team
has estimated; the team may disagree and Planning Poker decides. Order is my current priority guess, not a promise.

Sizing scale: S about 3 to 5 points, M about 8, L about 13, XL 20 or more (should be split). Our Sprint 1 estimates were too generous, so
I expect the real effort to be a bit higher than the guesses below.

## A. Stories named in the backlog for Sprint 2
| # | Candidate | SRS | Wireframes | Size | Depends on / notes |
|---|---|---|---|---|---|
| C1 | Admin dashboard: classes, tutors, enrollments, invite users (UI for the invitation API, resend) | FR-1.3, FR-1.4, FR-2.1 to 2.4, FR-2.8 | admin screens (to pick from the 66) | XL (split: C1a invite UI + resend M, C1b class/schedule/enrollment CRUD L, C1c dashboard summary S) | Needs admin CRUD API; invitation backend exists. This unblocks the "who creates data" question: today only the seed does |
| C2 | Student dashboard | FR-5.2, FR-5.5, FR-5.4 | student screens | M | Read APIs for own attendance, upcoming classes, amount owed. Attendance data exists (S1-17); grades and invoices do not |
| C3 | Parent dashboard (same data for each child; the SRS wants Parent/Student in one portal) | FR-5.1, FR-5.4 | parent screens | M (mostly reuse of C2) | parent to child link (FR-1.4 "correct child") not built yet |
| C4 | View reports (attendance rate first; grades and revenue later) incl. date range and export | FR-7.1 to 7.4 | report screens | L (attendance report only: M) | Needs admin role UI (C1), real data, and PDF/CSV export decision |
| C5 | PWA (manifest, service worker, installable, offline shell only) | NFR-1 (mobile browsers), SRS says no offline mode beyond this | none specific | S to M | Do after the student/parent pages exist. Note the SRS lists offline mode as out of scope, so scope = installable and fast, not offline data. Need to check the SRS wording with the lecturer |
| C6 | Payment integration, gateway TEST MODE (pay invoice, success and failure handling) | FR-4.4 to FR-4.6, FR-5.3, NFR-12 | payment screens | XL | Needs invoices (FR-4.1 to 4.3, 4.7) which are not in the list at all, so it is really "fee structure + invoice + pay". Javeria's plan in `docs/sprint2-integration-notes.md`; gateway choice is open and the sandbox details there are from memory |

## B. Carry-over items from Sprint 1 reviews and worklogs (small, concrete)
| # | Item | Source | Size |
|---|---|---|---|
| K1 | Real Brevo send: account, verified sender, catch `EmailError` at the invite, OTP and reset call sites (or outbox pattern) | Javeria Day 7, README limits | S to M |
| K2 | PostgreSQL run plus Alembic migrations (the code is meant to move, it has never run on it) | Abdul Rehman Javaid, S1-02, S1-19 | M |
| K3 | Move lockout and rate-limit counters from memory to the DB or Redis; per-account lockout can be abused (per-email DoS) | README section 8 | M |
| K4 | Forgot-password timing difference (about 20 ms) and per-IP bucket shared behind a proxy | README section 8 | S |
| K5 | Notification module: `notifications` table, events, delivery status, retry; at least one more channel besides email | FR-6.1 to 6.5, NFR-6; Javeria notes section 3 | L |
| K6 | Grade entry for tutors (screens 38 to 40), term history | FR-3.2, FR-3.4, FR-3.5 (refused on Day 4 as Sprint 2 scope) | L, needs a Term model |
| K7 | Accessibility debt: screen reader pass, contrast with a tool, Tab walk on all pages, real phone check, Playwright browser tests | S1-18 known gaps | M |
| K8 | Attendance details: last write wins on two tabs, "today" uses server time zone (academy time zone needed), deactivated students stay on the sheet | README section 8, my worklogs | S |
| K9 | Student/parent invite link to the correct class or child (FR-1.4 second half) | po-acceptance-day07, S1-05 | S to M (part of C1 or C3) |
| K10 | Platform Admin portal: academies, health view, audit trail | FR-1.7, FR-8.1 to 8.4, NFR-11 | L (later, not Sprint 2 unless there is room) |
| K11 | Fresh-clone README check and one-command setup on a clean machine | S1-15 gap | S |

## C. First thoughts on shape (to argue about, not decisions)
- Deadline 2 is the named list (student dashboard, admin dashboard, reports, PWA, payment). Rough total if everything is taken as written: C1 about 20 +
  C2 8 + C3 5 + C4 8 to 13 + C5 4 + C6 20 = 65 to 70 points, which is already my planning-velocity guess (60 to 70). The carry-over list K1 to K11 does not fit on top.
- Payments (C6) are the biggest risk: it needs invoices and fee structures first and the SRS wants billing logic separated (NFR-12). I would ask the team
  whether "fee structure + invoice + test-mode pay" is one story or three, and consider making C6 the first cut if we run late.
- Admin dashboard (C1) first: without it nothing but the seed creates data, and reports and student dashboards need data.
- Low-cost items to fit anywhere: K4, K8, K11, K7 in small slices.
- Questions for the lecturer/retro: is PWA required to work offline? Which payment gateway is acceptable for a test mode? Is an in-app notification enough as the second channel in FR-6.4?

## D. Not decided
Sprint goal, final scope, estimates, owners. All of that comes from Sprint 2 planning with the whole team. Only the ORDER below is my recommendation as PO.

## E. Recommended Sprint 2 order (PO, Day 10, after the final acceptance: 98 of 103)
Basis: deadline 6 Dec is about 15 working days from Mon 16 Nov. Sprint 1 accepted 98 points in 10 days, but about 23 of that was hardening and review work and our estimates were generous (we were far ahead of the burndown by Day 1 and then slowed down). My planning number stays 60 to 70 points per 10 working days, so I propose a commitment of about 70 points and treat the rest as stretch, with a written cut line. Points are my guesses, Planning Poker overrides them. Cumulative column computed in code.

| Order | Item | Pts | Cumulative | Why here | Suggested owner (to argue) |
|---|---|---|---|---|---|
| 1 | Close-out: S1-15 (Swagger dry run, README followed by someone other than Abdul Rehman Javaid) + K11 fresh-clone check | 2 | 2 | 1 point left from Sprint 1; do it on day 1, then it is gone | Abdul Rehman Javaid, Javeria as second person |
| 2 | Parked `client.ts` items: `account_disabled` mid-session, 422 text on bad session ids, fetch timeout, Retry-After fallback; 360 px click-through of auth pages in its Definition of Done | 3 | 5 | Maneeha's and Javeria's open findings; small and shared code, best done before more pages depend on it | Maneeha |
| 3 | K2 PostgreSQL run + Alembic migrations | 8 | 13 | Never run on PostgreSQL; money and invoice data (item 6) should not be our first PostgreSQL test | Abdul Rehman Javaid |
| 4 | C1a Admin: invite users UI + resend (screen for the invitation API); includes K9 link to class or child where it fits | 8 | 21 | Unblocks real invitations and removes "API only" from the demo | Maneeha UI, Javeria API |
| 5 | C1b Admin: classes, schedule, enrollment CRUD | 13 | 34 | Only the seed creates data today; student dashboard and reports need real data. Biggest single block, split into API then UI | Qurat ul Ain API, Maneeha UI |
| 6 | C6a Fee structure + invoice model and API (billing logic separate, NFR-12) | 8 | 42 | Payment needs invoices first; start early because the gateway question has to be answered by the lecturer in week 1 | Javeria, Abdul Rehman Javaid models |
| 7 | C2 Student dashboard (own attendance, upcoming classes, amount owed); the parent view reuses it (C3 if time) | 8 | 50 | Needs item 5 data and attendance (exists) | Qurat ul Ain API, Maneeha UI |
| 8 | C4 View reports: attendance report first, date range, CSV export | 8 | 58 | Needs admin role UI and data (items 4 and 5) | Qurat ul Ain |
| 9 | C6b Payment integration in gateway TEST MODE (pay invoice, success and failure) behind a payment interface | 12 | 70 | Biggest risk, so it starts as soon as 6 exists, not last | Javeria |
| 10 | C5 PWA: manifest, service worker, installable (offline data is out of SRS scope; confirm with lecturer) | 4 | 74 | Cheap, needs the pages to exist; also a safe filler if payment is blocked | Maneeha |
| 11 | C1c Admin dashboard summary tiles | 3 | 77 | Small; completes the "admin dashboard" named in the deadline | Qurat ul Ain |
| 12 | K1 Real Brevo send (account, verified sender, handle `EmailError` at call sites) | 5 | 82 | Real invitations only matter once admin UI exists; blocked by an outside account | Javeria |
| 13 | K9 invite to the right class or child (if not done in item 4) | 3 | 85 | FR-1.4 second half | Javeria |
| 14 | C3 Parent dashboard (reuse of C2) | 5 | 90 | SRS has Parent/Student in one portal; mostly reuse | Maneeha |
| 15 | K3 persistent lockout and rate limits, K4, K8, K7 (a11y slices) | 5+ | 95+ | Hardening that does not block the named list; take small slices anywhere there is a gap | whoever is free |

- **Commit line: items 1 to 9 = 70 points.** This covers the named deadline list except PWA and the admin summary (student dashboard, admin dashboard core, reports, payment). Items 10 and 11 are first stretch (74 and 77).
- **Cut line if we run late (cut in this order):** items 15, 14, 13, 12, then K-items; then C6b is reduced to a mock gateway adapter behind the interface, documented as such (never a half-working real gateway); C5 PWA stays because it is small. Do NOT cut items 3, 4, 5: everything else depends on them.
- **Deferred beyond Sprint 2 unless the lecturer says otherwise:** K5 notification module (FR-6), K6 grade entry (FR-3.2, needs a Term model), K10 platform admin portal (FR-1.7, FR-8). I refused the first two on Day 4 for the same reason.
- **Dependencies in one line:** 3 before 6 and 9; 4 and 5 before 7 and 8; 6 before 9; 2 before any new page.
- **Process changes proposed for the retro (so the order is not wrecked at the end):** a "second-person run" column on the board with the reviewer named on the first day of each story; personal ports and name-tagged scratch folders in the README; the PO accepts every story as it hits the column, not in one pass on the last days; estimate with Sprint 1's measured pace (no more 5-point stories done in an hour).
- **Questions to settle in week 1 (they can change the order):** is PWA required to work offline? Which payment gateway is acceptable for test mode? Is an in-app notification enough as the second channel (FR-6.4)? Is a CSV export enough for reports or is PDF required?
