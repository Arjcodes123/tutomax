# Sprint 2: Product Owner acceptance pass 4 (Day 8, Sat 5 Dec 2026, round 2, final), by Qurat ul Ain

Update to passes 1 to 3; whatever is not listed here stands as written there. Same rule as before: a story is accepted only after a second person has run it and written it down. The runs below are mine, on teammates' work, written the same day. Nothing is accepted on a teammate's own report.

## Verdicts
| Story | Pts | Verdict | Basis (the run is in the section further down) and what is not covered |
|---|---|---|---|
| S2-13 PWA | 4 | **Accepted in reduced scope** | Run A: 5 component tests, the built app, the browser's own installability test with no error, icons with the declared sizes, worker controls the page, shell opens with the network off, no `/api` URL in the cache (3 of 3). **Not covered:** a real phone, the real install prompt, Lighthouse, HTTPS (the worker needs it in production, S2-25). Finding: the first visit is not cached until a second load, so going offline straight after the very first visit can show nothing |
| S2-17 parent dashboard | 5 | **Accepted in reduced scope** | Run C: 7 page tests plus a browser run as a real parent: the child list follows the links the admin makes and removes; the admin screen and Javeria's API answer 19 of 20 checks (the one miss is my own script's expectation). **Not covered:** fees filtered by child (the Fees page shows all linked children's invoices), a layout check of the parent home at three widths by me |
| S2-21 audit trail | 7 | **Accepted** | Run F: 23 backend tests; a fee creation and a tax-rate change appear in the page with who, when, old and new value; search works; at 360, 768 and 1280 px no sideways scroll, targets 24 px, axe clean; direct SQL `UPDATE` and `DELETE` on `audit_log` are refused by the database. **Not covered:** a platform-wide audit page (screens 62 and 63 for the Platform Admin); `DROP TABLE` is not refused (it is not an edit of an entry, but a person with database access can remove the table) |
| S2-22 Platform users and health | 5 | **Accepted in reduced scope** | Run G: 9 backend tests; users list with search, no password or token in the page; health shows checks and counts and the dev-key warning with no secret value; 200 for the Platform Admin, 403 for an Academy Admin and a tutor, 401 signed out; three widths clean. **Not covered:** screen 60 (user detail with Save Changes and Deactivate) is not built; wording differs from the wireframe (see the conformance report) |
| S2-08 invite users and links | 8 | Still accepted, **now in full scope** | The part cut on Day 5 (link a parent to a child) is built and run: Run B (screen, 19 of 20 in a browser) and Javeria's API tests (21 passed) |
| S2-19 notifications | 13 | Still accepted. Day 8 additions run | Run D: `test_notifications_admin` 21 and `test_notifications` 20 pass; the Notifications page (delivery status) is clean at three widths. **Defects found (not accepted yet): the Alerts page for students and parents (screens 52, 53, Maneeha) fails two axe rules at all three widths: colour contrast and a label that does not contain its visible text ("Mark as read")** |
| S2-24 quality | 8 | **Not accepted** | The demo path from an empty database passes 3 of 3 (Run A2), but the keyboard walk, my own contrast and keyboard share and a real phone check were not done |
| S2-25 deployment readiness | 5 | **Not accepted** | Nothing is deployed and Docker is not installed here. I read `Dockerfile`, `render.yaml`, the entrypoint and the production guard and ran `test_deployment` (24 passed); they agree with each other. `dev.cmd -Empty` with a console (the hidden password prompt) was not run by anyone but its author. Needs a host with HTTPS |
| S2-16 PostgreSQL | 8 | **Not accepted: needs a real PostgreSQL server** | Run H (offline checks) passes, but PostgreSQL has never accepted any of this SQL |
| S2-20 Brevo email | 5 | **Not accepted: needs a real Brevo key and a verified sender** | Everything up to that point is built and run against a mock |
| S2-23 hardening | 7 | **Not accepted** | Lockout burst and per-IP limits are fixed; two-tab attendance and deactivated students on the roster sheet are not done |
| S2-18 grades | 11 | **Not accepted** | My own work; no second person has run the pages |
| S2-09 classes and enrollment | 15 | **Not accepted** | My remaining parts (screen 21, filters, leave) have no second-person run |
| S2-26 submission | 6 | **Not accepted** | Closed after everything else |

## Totals
Accepted **18 stories, 123 of 188** points: the 14 of pass 3 (102) plus S2-13 (4), S2-17 (5), S2-21 (7), S2-22 (5). Not accepted 65: S2-09 15, S2-16 8, S2-18 11, S2-20 5, S2-23 7, S2-24 8, S2-25 5, S2-26 6. 123 + 65 = 188. Accepted does not mean complete: "reduced scope" is written in each row.

## Stays not accepted, said plainly
- **S2-16** needs a real PostgreSQL server (the owner's). **S2-20** needs a real Brevo key and a verified sender (the owner's). **S2-25** needs a host and Docker. These three cannot be accepted by more code.
- S2-09, S2-18, S2-23 and S2-24 are not accepted because the written runs or the work itself are missing, not because of the owner.

## The runs
All on this laptop, one stack at a time, ports 8671 and 5671 (own SQLite file, own outbox, stopped afterwards).

**Run A (Maneeha's S2-13).** (1) `src/pwa` Vitest, 5 tests, pass. (2) `npm run build` passes (486.8 kB JS). (3) `npm run e2e:pwa`: 3 of 3 (manifest, icons and installability; worker takes over and the shell opens offline; a signed-in page says it is offline). (4) Read `sw.js`, the manifest and `register.ts`: `/api` never handled; navigations network first; hashed files cache first. Findings: the "controller" wait in the first test is always true (harmless); first-visit caching as above.

**Run A2 (Maneeha's Playwright suite, S2-24).** `npm run e2e` on my ports from an empty database: first attempt **0 of 3**, then **3 of 3** after two fixes in her spec. Cause of the first failures: the new link block makes the Users page slower and exposed two waits in her spec (one waited for "not exactly one option", which is also true for zero options; one text matched both the green notice and the list row). I changed those two lines in `e2e/demo-path.spec.ts` (wait until the class list has more than one option; use the class heading and `.first()`). Laptop 58 s, tablet 45 s, mobile 62 s.

**Run B (my admin link screen on Javeria's API, real browser).** Seeded academy, admin signs in. 20 checks at 1280, 768, 360 px: the block lists the two seeded links; no sideways scroll, targets 24 px, axe clean at all three widths; **Keep** leaves the link; **Yes, remove** removes it and the list says 1; the real parent Farah then sees Zain and no longer Ayesha; link made again; making the same link again gives "This parent is already linked to this student."; a tutor gets 403 on the list. **19 passed, 1 failed:** the last check expected the empty-choice message after a failed duplicate, but the form correctly keeps the chosen values; the empty-choice message is covered by a unit test. Backend: `test_parent_links` 21 passed.

**Run C (Maneeha's parent page).** `src/parent` Vitest 7 passed; the parent browser step of Run B. No layout check of the parent home by me.

**Run D (Javeria's S2-19 changes).** `test_notifications_admin` 21, `test_notifications` 20 (the summary line test Abdul Rehman Javaid reported as failing now passes), `test_parent_links` 21: **62 passed**. Browser: Notifications page, both tabs, three widths. First run: the Email preview links were under 24 px tall at all three widths; I fixed it in `Notifications.tsx` (class `tap-link`) and reran (see worklog). Alerts page defects as above (Maneeha's area).

**Run F (Abdul Rehman Javaid's S2-21).** `test_audit_trail` 23 passed. Browser: admin opens Settings and audit trail, fee creation is listed; tax rate changed from 0.00 to 17 shows "tax rate 0.00 to 17.00" by Nadia Farooq (Academy Admin) with the time; search "tax" finds it, a text that matches nothing shows no entries; clean at three widths. SQL: `UPDATE` and `DELETE` refused ("audit_log is append-only"); `DROP TABLE` allowed.

**Run G (S2-22).** `test_platform_users` 9 passed. Browser as Platform Admin: users list (seeded names present, no hash text), search "sana" keeps Sana and drops Nadia, health page checks and counts, dev-key warning without the key; three widths clean; API 200 for the Platform Admin, 403 for an Academy Admin on both routes and a tutor on audit and settings, 401 signed out; a signed-out visit to `/platform/users` goes to the sign-in page. **32 of 33 passed; the one failed check was my wrong expectation** (the seeded tax rate is 0.00, not 16.50); the page was right.

**Run H (S2-16 offline, S2-25 files).** `test_postgres_offline` **31** passed (he wrote 30; a table was added since), `test_deployment` 24, `test_audit_trail` and `test_platform_users` as above: 87 passed in one run. Review against the files: the migration test compares column type and NOT NULL but computes the default and never compares it (`_default` is unused); foreign keys, unique and check constraints are not compared; the raw-SQL scan finds `text("` only on one line, so a statement split over lines would pass; the head is now 0011, not 0010 as his checklist says. None of this invalidates the claim "SQL is generated for PostgreSQL"; it narrows "agrees with the models" to types, NOT NULL and indexes. `render.yaml` and the entrypoint agree (jobs pass their command to the entrypoint; the production guard runs only in the API).

## Sprint-level criteria
| # | Criterion | Today |
|---|---|---|
| 5 | Class, tutor, schedule, invite and enroll a student | Met: the walk from an empty database passes 3 of 3 (Run A2) |
| 6 | Student sees attendance and upcoming classes | Met |
| 7 | Attendance report with CSV download | Met |
| 8 | Installable PWA | Met in a headless browser (Run A); not on a real phone |
