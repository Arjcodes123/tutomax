# Tutomax - Sprint 2 Test Cases and Scripts

Project: Tutomax. Sprint 2: Mon 30 Nov to Sat 5 Dec 2026 (simulated calendar). Same layout as the Sprint 1 document (`submission/markdown/4_Test_Cases_and_Scripts.md`), which still covers login, invitations, OTP, reset, tutor schedule and attendance.
Sources: `app/backend/tests/`, `app/frontend/src/**/*.test.tsx`, `app/frontend/e2e/`, `docs/api-contract.md` (v0.19), `reference/SRS_text_v1.1.txt`, the Day 8 worklogs. The full list of tests (one row each) is `submission/sprint2/Test_Inventory.csv`, made by `python sprint/tools/sprint2_test_inventory.py` (collects, does not run).

## 1. Overview

### 1.1 Counts (script output, Sat 5 Dec; collection only, not a pass count)
| Suite | Files | Test functions | Cases when parametrized tests expand |
|---|---|---|---|
| Backend pytest `app/backend/tests` | 61 | 679 | 1061 |
| Frontend vitest `app/frontend/src` | 23 | 291 | 291 |
| Playwright `app/frontend/e2e` | 4 | 6 | 6 (written, needs a browser; run separately: 3 of 3 end-to-end tests and 204 of 204 conformance states passed) |

Counts per area are in `submission/sprint2/Test_Inventory_by_area.csv`. A pass result is only claimed where a run is named in section 4; the final full runs on 5 Dec 2026 are in `5_Test_Results`: backend 1061 passed, frontend 343 passed (the static count above is lower because it cannot see every test written inside loops and shared helpers), end-to-end 3 of 3, conformance 204 of 204.

### 1.2 How to run
- Backend, one file: `cd app/backend; python -m pytest tests/test_alerts_inbox.py -q` (own temporary SQLite database). Full suite: `python -m pytest -q` (takes minutes on a slow laptop).
- Frontend: `cd app/frontend; npx vitest run src/alerts` and `npx tsc -b`. Frontend tests can time out under load; rerun.
- Live run: `.\dev.cmd -Reset` (seeded) or `.\dev.cmd -Empty` (no seed, creates the Platform Admin). Private copy: set `TUTOMAX_DATABASE_URL`, `TUTOMAX_OUTBOX_DIR`, pass `-BackendPort`.

### 1.3 Conventions
Columns: ID, Requirement (SRS id or story), Steps, Expected result, Covered by. **Covered by** is `BE file::test` (automated backend), `FE file` (automated frontend), `RUN` (a written live run, section 4) or `MANUAL` (steps for a person, **not run by the team** unless section 4 says so). Status column: **Auto** = automated test exists; **Run** = also run live; **Manual only**; **Not run**.

## 2. Test cases by area

### 2.1 Tutor sign-up with academy code and approval (FR-1.8 to 1.12, UC-11, UC-12, NFR-14)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-SU-01 | FR-1.8 | Onboard an academy as Platform Admin | Academy gets an 8-character code without 0, O, 1, I, L | BE test_platform_manage.py (code tests); test_join_requests.py::test_code_is_the_own_academys_and_regenerate_replaces_it | Auto |
| TC-S2-SU-02 | FR-1.9, UC-11 | Sign up with name, email, password, LinkedIn profile and a valid code | 202; pending unverified tutor; code email sent | BE test_signup.py::test_sign_up_creates_a_pending_unverified_tutor_and_sends_the_otp | Auto |
| TC-S2-SU-03 | FR-1.9 | Sign up with a wrong, replaced or suspended-academy code | Same message "That academy code is not valid"; nothing created, no mail | BE test_signup.py::test_wrong_code_creates_nothing_and_sends_nothing, test_replaced_code_gives_the_same_answer, test_suspended_academy_code_gives_the_same_answer | Auto |
| TC-S2-SU-04 | FR-1.10 | Verify the code, then log in as the pending tutor | No tutor portal, no academy data, academy name never shown | BE test_signup.py::test_whole_chain_ends_pending_and_never_names_the_academy; test_auth_pending.py | Auto |
| TC-S2-SU-05 | FR-1.11, UC-12 | Admin lists pending requests of own academy | Only own, verified, pending tutors, oldest first | BE test_join_requests.py::test_list_has_only_own_verified_active_pending_tutors_oldest_first; FE join-requests.test.tsx | Auto |
| TC-S2-SU-06 | FR-1.11, UC-12 | Admin approves | Tutor active, approval mail sent, same session works; email outage still approves | BE test_join_requests.py::test_approve_activates_mails_and_the_same_cookie_works, test_approve_with_email_outage_still_approves_and_says_so | Auto |
| TC-S2-SU-07 | FR-1.11, UC-12 | Admin rejects | Account deleted, rejection mail, same email can sign up again | BE test_join_requests.py::test_reject_deletes_account_and_tokens_and_the_email_can_sign_up_again | Auto |
| TC-S2-SU-08 | FR-1.11 | Regenerate the academy code | Old code stops at once | BE test_join_requests.py::test_code_is_the_own_academys_and_regenerate_replaces_it | Auto |
| TC-S2-SU-09 | FR-2.7, NFR-4 | Decide another academy's request; other roles; two admins at once | 404 untouched; 403; one winner | BE test_join_requests.py::test_another_academys_request_is_404_and_untouched, test_other_roles_get_403_and_nothing_changes, test_simultaneous_decisions_have_one_winner | Auto |
| TC-S2-SU-10 | FR-1.12 | Sign up or accept invitation with a bad or missing profile address | Refused with field error; valid forms stored normalised | BE test_signup_linkedin.py (all) | Auto |
| TC-S2-SU-11 | NFR-14 | 10 attempts per hour per address; wrong code and field errors count | Rate limited, survives restart | BE test_signup.py::test_ten_attempts_per_hour_counting_wrong_codes_and_field_errors; test_rate_hits.py | Auto |
| TC-S2-SU-12 | FR-1.9 | Registered email signs up | Same answer as a new email (no enumeration) | BE test_signup.py::test_registered_email_gets_the_same_answer_and_only_a_notice | Auto |
| TC-S2-SU-13 | UC-11 in the browser | Sign-up page, code step, pending screen | Screens N1 to N3 | FE signup.test.tsx | Auto (jsdom); browser walk **Manual only** |

### 2.2 Invitations, links to parents and children (FR-1.3, 1.4, UC-1)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-INV-01 | FR-1.3 | Admin invites tutor, student, parent | Mail with link to /invite/accept; accept works; old link 410 | BE test_email_flows.py::test_invitation_mails_carry_a_link_that_opens_the_accept_page_for_each_role; test_invites.py | Auto |
| TC-S2-INV-02 | UC-1 | Student invited into a class; parent invited with a child | Enrolled / linked at accept; false when class or child gone | BE test_invitation_links.py | Auto |
| TC-S2-INV-03 | UC-1 | List open invitations, resend | New link works, old dies; failed mail keeps old link | BE test_invitation_list_resend.py | Auto |
| TC-S2-INV-04 | FR-1.3 | Two accepts at once; weak password | 410 not 500; link not burnt | BE test_invites_hardening.py | Auto |
| TC-S2-INV-05 | S2-08 | Admin links an existing parent to a child, lists, removes | 201/200; duplicate 409; other academy 404 | BE test_parent_links.py::test_admin_links_an_existing_parent_lists_and_removes, test_linking_twice_is_409_and_other_ids_are_404; FE parent-links.test.tsx | Auto; FE page re-run 7 of 7 (section 4) |

### 2.3 Classes, schedule, enrollment (FR-2.1 to 2.5, 2.8, UC-2, UC-10)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-CLS-01 | FR-2.1 | Create, edit, deactivate a class | Dates, codes, tutor rules; history kept | BE test_admin_classes.py (create_list_and_read, deactivate_keeps_history_and_closes_the_class) | Auto |
| TC-S2-CLS-02 | FR-2.2 | Assign another tutor | Class moves to that tutor's portal | BE test_admin_classes.py::test_assign_another_tutor_moves_the_class_to_their_portal | Auto |
| TC-S2-CLS-03 | FR-2.3 | Build and edit the schedule | Sessions created inside class dates | BE test_admin_schedule.py; FE schedule-enrollment.test.tsx | Auto |
| TC-S2-ENR-01 | FR-2.4, 2.5 | Enroll mid-term with start and end date | Listed, overlap refused, rejoin allowed | BE test_enrollment.py::test_enroll_mid_term_and_list, test_enroll_refuses_overlap_and_inactive_class_but_allows_rejoining | Auto |
| TC-S2-ENR-02 | FR-2.8, UC-10, NFR-10 | Transfer a student | Old enrollment ended, new opened, attendance kept, tutor rosters follow | BE test_enrollment.py::test_transfer_ends_the_old_one_and_keeps_its_attendance, test_tutor_rosters_follow_the_transfer | Auto |
| TC-S2-ENR-03 | FR-2.7 | Another academy's class or student | 404, nothing created | BE test_enrollment.py::test_other_academy_is_always_404_and_nothing_is_created | Auto |
| TC-S2-ENR-04 | FR-2.5 | Student leaves (ends all enrollments) | Rows kept, read-only | BE test_admin_student_detail.py | Auto |

### 2.4 Fees, invoices, payments (FR-4.1 to 4.7, UC-6, UC-7, NFR-7, NFR-12)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-FEE-01 | FR-4.1 | Create, edit, deactivate fee per class or academy | Validation, invoiced fee keeps class and cycle | BE test_billing_api.py (create_academy_wide_and_class_fee, edit_and_deactivate, invoiced_fee_keeps...); FE fees.test.tsx | Auto |
| TC-S2-FEE-02 | FR-4.2, FR-4.3, NFR-7 | Generate invoices twice | One invoice per student and period; tax on the total | BE test_billing_generate.py::test_class_fee_creates_one_invoice_with_the_academys_tax_and_a_second_run_changes_nothing | Auto |
| TC-S2-FEE-03 | FR-2.8 | Invoices after a transfer | Charged once, no double | BE test_billing_generate.py (transfer tests) | Auto |
| TC-S2-FEE-04 | FR-4.7 | Invoice list by status (paid, unpaid, overdue) | Counts and filters right | BE test_billing_api.py::test_list_statuses_counts_order_and_filters | Auto |
| TC-S2-PAY-01 | FR-4.4, UC-6 | Student or parent pays in test mode | Invoice paid, attempt recorded | BE test_payments.py::test_success_marks_the_invoice_paid_and_the_admin_sees_the_attempt; FE student/fees.test.tsx | Auto |
| TC-S2-PAY-02 | FR-4.6 | Card declined, then retry | Invoice stays unpaid, reason shown, retry pays | BE test_payments.py::test_decline_then_retry_pays, test_other_test_cards_fail_with_a_reason | Auto |
| TC-S2-PAY-03 | FR-4.5 | Webhook: bad signature, repeated, wrong amount | Rejected; idempotent; money mismatch never pays | BE test_payments.py::test_webhook_rejects_wrong_missing_and_old_signatures, test_the_same_message_twice_changes_nothing, test_money_that_does_not_match_never_pays | Auto |
| TC-S2-PAY-04 | FR-5.4 | Another family's invoice | 404 | BE test_payments.py::test_other_peoples_invoices_are_404_for_detail_and_pay | Auto |
| TC-S2-PAY-05 | FR-4.4 real gateway | Pay with a real Paddle sandbox card | - | none | **Not run** (needs the owner's Paddle sandbox keys; only the fake gateway exists) |

### 2.5 Grades, terms, reports (FR-3.2 to 3.5, FR-7.1 to 7.4, UC-4, UC-8)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-GRD-01 | FR-3.2, UC-4 | Tutor saves scores for own class and term | Rows appended, earlier values stay | BE test_teacher_grades.py::test_save_appends_rows_and_earlier_values_and_terms_stay | Auto |
| TC-S2-GRD-02 | FR-3.2 | Bad score; nan or infinity | Row named, nothing saved | BE test_teacher_grades.py::test_a_bad_score_names_the_row_and_saves_nothing, test_nan_and_infinity_in_raw_json_are_refused | Auto |
| TC-S2-GRD-03 | FR-3.3 | Tutor grades a class not theirs | Refused | BE test_teacher_grades.py::test_a_tutor_cannot_see_or_grade_a_class_they_do_not_teach | Auto |
| TC-S2-GRD-04 | FR-3.4, 3.5 | Admin and student read history | Newest term first; ended enrollment grades stay | BE test_grade_history.py; test_admin_student_detail.py (student grades) | Auto |
| TC-S2-GRD-05 | S2-18 | Create terms; overlap refused | 201; overlap 422/409 | BE test_terms.py | Auto |
| TC-S2-RPT-01 | FR-7.1, 7.3 | Attendance report by class, student, academy | Rows right; other academy never included | BE test_reports.py::test_attendance_by_class_for_the_academy, test_revenue_scopes_and_other_academy_data_is_never_included | Auto |
| TC-S2-RPT-02 | FR-7.2 | Monthly, quarterly, custom range | Calendar periods | BE test_reports.py::test_monthly_and_quarterly_periods_are_calendar_ones | Auto |
| TC-S2-RPT-03 | FR-7.4 | Export CSV | Same rows, formulas protected, BOM for Excel | BE test_reports.py::test_csv_export_has_the_same_rows_and_protects_formulas | Auto |
| TC-S2-RPT-04 | FR-7.1 | Grade trends report | - | none | **Not built, not tested** (screen 29) |

### 2.6 Notifications, in-app alerts, emails (FR-6.1 to 6.5, NFR-6, UC-7)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-NOT-01 | FR-6.1 | Run the notification command after an absence | Student and linked parent mailed once; correction before the run sends nothing | BE test_notifications.py::test_an_absence_mails_the_student_and_the_linked_parent_once | Auto |
| TC-S2-NOT-02 | FR-6.2, UC-7 | Invoice due within 3 days / overdue; admin reminder button | One reminder each; button every press | BE test_notifications.py::test_which_invoices_are_reminded, test_the_admin_button_is_recorded_each_time | Auto |
| TC-S2-NOT-03 | FR-6.3 | Report-ready mail (automatic and by button) | Once per admin and month; button 201 | BE test_notifications_admin.py (report-ready tests) | Auto |
| TC-S2-NOT-04 | FR-6.5, NFR-6 | Admin list of status, retry by hand, automatic retry (3 tries) | Status counts; 409 when not retryable | BE test_notifications_admin.py; FE admin/notifications.test.tsx | Auto |
| TC-S2-NOT-05 | FR-6.1 to 6.3, screens 52, 53 | Student or parent opens Alerts | Own sent messages newest first; empty state | BE test_alerts_inbox.py::test_a_student_sees_own_absence_alert_newest_first_and_the_parent_sees_hers, test_empty_state_for_a_person_with_no_alerts; FE alerts/alerts.test.tsx | Auto; API also run live (section 4) |
| TC-S2-NOT-06 | contract 23 | Mark one read, mark all read, unread count | Idempotent; counts follow | BE test_alerts_inbox.py::test_mark_one_read_is_idempotent_and_changes_the_count, test_read_all_marks_only_own_rows | Auto |
| TC-S2-NOT-07 | FR-5.4 | Read another person's alert; other academy; failed or pending rows; signed out; pending account | 404 / hidden / 401 / 403 | BE test_alerts_inbox.py (other tests) | Auto |
| TC-S2-NOT-08 | FR-6.4 | Second channel (messaging) | - | none | **Not built, not tested** |
| TC-S2-EML-01 | Emails | Every mail kind: sign-up code, invitation, reset, approval, rejection, receipt, reminder, absence, report | Text right, no secret, link opens a real page | BE test_email_flows.py::test_every_link_in_every_mail_is_a_page_that_exists; test_email_service.py; test_email_outbox.py | Auto |
| TC-S2-EML-02 | NFR-12 | Email preview page lists the outbox | Academy admin sees own academy only | BE test_email_outbox.py; FE admin/notifications.test.tsx | Auto |
| TC-S2-EML-03 | Real delivery | Send one mail through Brevo | - | none | **Not run** (needs the owner's Brevo key and verified sender; `docs/email-delivery.md`) |

### 2.7 Login lockout and rate limits (NFR-4, S2-23)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-LCK-01 | FR-1.1 | 5 wrong passwords for one address | 5 x 401 then 429; lock survives restart | BE test_login_lockout.py::test_failures_are_stored_and_the_fifth_locks, test_the_lock_survives_a_restart | Auto |
| TC-S2-LCK-02 | S2-23 | 30 simultaneous wrong guesses | At most 5 checked | BE test_login_lockout.py::test_a_burst_of_wrong_guesses_checks_at_most_five | Auto + Run (30 threads on a live server: 5 x 401, 25 x 429; section 4) |
| TC-S2-LCK-03 | S2-23 | Right password while locked | Also refused (documented price of the design) | RUN | Run |

### 2.8 Audit trail (FR-8.3, 8.4, NFR-11, UC-9)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-AUD-01 | FR-8.3 | Create, change, deactivate a fee; change a setting | Entry for each, with who, when, old and new | BE test_audit_trail.py::test_creating_changing_and_deactivating_a_fee_write_three_entries, test_settings_change_is_recorded_and_returned | Auto + Run |
| TC-S2-AUD-02 | NFR-11 | Save without a change; refused change | No entry | BE test_audit_trail.py::test_an_unchanged_save_writes_nothing, test_a_refused_change_leaves_no_entry | Auto + Run |
| TC-S2-AUD-03 | FR-8.4, UC-9 | Search by text, kind, action, dates | Right entries, academy day | BE test_audit_trail.py::test_search_by_text_actor_type_action_and_dates | Auto + Run; FE admin/audit.test.tsx |
| TC-S2-AUD-04 | NFR-11 | Edit or delete an entry by route or SQL | 404/405; database trigger refuses | BE test_audit_trail.py::test_the_orm_and_the_database_refuse_to_change_or_delete_an_entry | Auto + Run (SQL on SQLite) |
| TC-S2-AUD-05 | FR-8.3 | Academy code value in the trail | Never stored | BE test_audit_trail.py::test_the_academy_code_never_appears_in_the_trail | Auto |
| TC-S2-AUD-06 | NFR-11 on PostgreSQL | The same triggers on PostgreSQL | - | SQL generated only (BE test_postgres_offline.py) | **Not run** (no PostgreSQL server) |

### 2.9 Platform Admin: academies, users, health (FR-1.7, 8.1, 8.2)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-PLT-01 | FR-8.1 | Onboard, suspend, reactivate academy | Admin invited, code made | BE test_platform.py, test_platform_manage.py; FE platform/platform.test.tsx | Auto |
| TC-S2-PLT-02 | FR-8.1 | Users across academies, search, filters | Right counts, no hash or token | BE test_platform_users.py::test_users_of_every_academy_with_their_academy, test_filters_and_search | Auto + Run |
| TC-S2-PLT-03 | FR-8.2 | Health view | Checks for database, migrations, key, email, payments; no secret | BE test_platform_users.py::test_health_reports_checks_counts_and_never_a_secret | Auto + Run |
| TC-S2-PLT-04 | NFR-4 | Academy admin or signed out calls platform routes | 403 / 401 | BE test_platform_users.py::test_nobody_but_the_platform_admin_sees_users_or_health | Auto + Run |

### 2.10 Student and parent dashboards, PWA (FR-5.1 to 5.5, NFR-1)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-STD-01 | FR-5.2 | Student dashboard | Own marks only; ended enrollments kept; amount due | BE test_student_dashboard.py; FE student/student-home.test.tsx | Auto |
| TC-S2-PAR-01 | FR-5.1 | Parent with two children switches child | Only that child's data | BE test_parent_links.py::test_a_parent_with_two_children_switches_between_them_and_sees_no_other_child; FE parent/parent-home.test.tsx | Auto |
| TC-S2-PAR-02 | FR-5.4 | Unlinked, deactivated or other-academy child | Same 404 | BE test_parent_links.py::test_a_deactivated_or_unlinked_child_disappears_and_a_removed_link_closes_the_door, test_a_link_across_academies_shows_nothing | Auto |
| TC-S2-PAR-03 | FR-5.5 | Ended enrollment | Read-only history, no new sessions or charges | BE test_student_dashboard.py, test_grade_history.py | Auto |
| TC-S2-PWA-01 | NFR-1, S2-13 | Manifest, icons, service worker for the app shell | Present and valid | FE pwa/pwa.test.tsx; e2e/pwa.spec.ts | Auto (jsdom); Playwright **not run** here |
| TC-S2-PWA-02 | NFR-1 | Install on a real phone; use at 360, 768, 1280 px | Installable, no horizontal scroll | MANUAL | **Manual only, not run** (no real phone) |

### 2.11 Deployment readiness, database (S2-16, S2-25)
| ID | Requirement | Steps | Expected | Covered by | Status |
|---|---|---|---|---|---|
| TC-S2-DEP-01 | S2-25 | `dev.cmd -Empty` with the password from the environment | Database with 1 user, 0 academies, stamped head, admin logs in to /platform | RUN | Run (section 4); hidden password prompt **not run** |
| TC-S2-DEP-02 | S2-25 | `dev.cmd` seeded | 2 academies, 5 classes, API healthy | RUN; BE test_seed.py | Run |
| TC-S2-DEP-03 | S2-25 | Production settings unsafe | Server refuses to start naming the setting | BE test_deployment.py | Auto |
| TC-S2-DEP-04 | S2-16 | Migrations up and down, SQL for PostgreSQL | Head 0011, `alembic check` clean | BE test_migrations.py, test_postgres_offline.py | Auto; PostgreSQL itself **Not run** |

## 3. Manual script (browser) for what automation does not cover
Setup: `.\dev.cmd -Reset`, open http://localhost:5173, outbox folder `app/backend/outbox` (or Admin > Notifications > Email preview). Password for seeded users: see `app/backend/app/seed.py`.
1. **Tutor sign-up (UC-11)**: platform.admin@tutomax.test onboards an academy, read its code. Sign up as a new tutor with a wrong code (message), then the right code, enter the code from the outbox, see the pending screen. Expected: academy name never shown.
2. **Approval (UC-12)**: admin@brightminds.test, Join requests, approve. Outbox has the approval mail; the tutor can now log in to the tutor portal. Reject a second tutor: mail, and the same address can sign up again.
3. **Invitations**: invite a student into a class and a parent with a child; open each mail link; accept; code mail arrives.
4. **Fees and payment**: create a fee, generate invoices, log in as the student, pay with the declined test card then the good card; receipt mail in the outbox.
5. **Alerts**: run `python -m app.notifications.send`, log in as the student or parent, open Alerts (screen 52), open one, see the unread number drop; a person with none sees screen 53.
6. **Audit**: change a fee and the tax rate, open Settings and Audit Trail, search.
7. **Platform**: Users and Health pages as the Platform Admin.
8. **Layout**: repeat 1 to 7 at 360, 768 and 1280 px. **Not run by any team member in a real browser during Sprint 2 round 2.**

## 4. Written runs behind the "Run" status (Javeria, Sat 5 Dec, round 2; own private databases, ports 8571 and 8572, stopped afterwards)
- **`dev.cmd -Empty -NoFrontend`** (password from `TUTOMAX_PLATFORM_ADMIN_PASSWORD`): counts users 1, academies 0, classes 0, invitations 0, notifications 0, audit entries 0; alembic version 0011; login of the Platform Admin 200 to `/platform`; wrong password 401; users list total 1; health `attention` (development key, demo mode, no real email, fake payments). Not exercised: the hidden password prompt.
- **`dev.cmd` seeded**: "created and seeded 24 tables (26 incl. alembic), 2 academies, 5 classes, 33 sessions"; 16 users, 27 enrollments; API healthy.
- **S2-21 audit trail (live)**: create fee, change fee, change tax rate, deactivate: entries appear newest first; the fee change shows old 1234.50 and new 1500.00; actor "Nadia Farooq"; a same-value save wrote nothing; search by the fee name finds its entries; bad date 422; tutor 403; signed out 401; PUT, PATCH and DELETE on an entry refused (404/405); SQL `UPDATE` and `DELETE` on `audit_log` refused with "audit_log is append-only", row count unchanged. 21 of 21 checks on the first run (first-run aborted at the platform part because my own SQLite connection held a lock; script fixed, not the product).
- **S2-22 platform users and health (live)**: total users 16 equals the SQL count; no password or hash text in the answer; search `nadia` 1; role filter; `limit=201` 422; health: database and migrations ok, `users` count equals SQL, status `attention`; academy admin gets 403 on both; signed out 401. Second run total: 32 of 34 checks passed; the 2 "failures" were my script expecting 4 new audit entries when the tax rate was already 7.5 from the first run (a no-change save correctly wrote nothing), so 3 were new. Product behaved correctly.
- **Lockout burst (live, 30 simultaneous wrong guesses, real server)**: 5 x 401 and 25 x 429; 5 failure rows; the right password also refused while locked (429).
- **Alerts API (live)**: after `python -m app.notifications.send --date 2026-12-07` the seeded admin has 1 alert ("Your reports for 2026-11 are ready."), unread 1; mark read gives unread 0; read-all marks 0; the seeded parent sees 0 and gets 404 for that alert id.
- **Tests run today**: `test_alerts_inbox.py` 11 passed (with `test_migrations.py` 18 passed together); `test_notifications.py` 20 passed (the `test_command` failure ARJ reported does not occur: the file already expects the new summary line); frontend `notifications.test.tsx` 6 of 6; `parent-links.test.tsx` and `alerts.test.tsx` 12 of 12; `tsc -b` clean at the end (it reported an error in `src/components/LogoutDialog.tsx` earlier, in Maneeha's folder, gone on the last run).
- **Not run**: the whole suites, any browser, Playwright, PostgreSQL, real Brevo, Paddle sandbox, a real phone.
