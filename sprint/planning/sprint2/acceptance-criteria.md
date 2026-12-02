# Sprint 2 acceptance criteria (Product Owner: Qurat ul Ain)

## Sprint-level (the demo must show all of this from an empty database)
1. A Platform Admin, created with the setup command, onboards a new academy and invites its first Academy Admin.
2. The Academy Admin accepts the invite, verifies the OTP and lands on the admin dashboard (empty state for a new academy).
3. A tutor signs up with the academy code, verifies the OTP, sees "Waiting for approval", and cannot open any tutor page.
4. The Academy Admin approves the tutor; the tutor signs in and lands on My Schedule.
5. The Academy Admin creates a class, assigns the tutor, builds the schedule, invites a student and enrolls them.
6. The tutor sees the session, takes attendance; the student signs in and sees that attendance and the upcoming classes.
7. The Academy Admin runs an attendance report for a date range and downloads it as CSV.
8. The app can be installed as a PWA from Chrome.
9. All backend and frontend tests pass, `npm run build` passes, and the README explains the new flows.

## S2-05 / S2-06 / S2-07 tutor sign-up (CR-01)
- Given a valid academy code, When I sign up, Then I get an OTP email and, after verifying, a pending account.
- Given a wrong, old (regenerated) or suspended academy's code, When I sign up, Then I see "That academy code is not valid. Please check the code with your academy." and no account is created.
- Given an email that already has an account, When I sign up, Then the screen looks the same as a success, no second account exists, and the owner gets a notice email.
- Given a pending account, When I sign in, Then I see "Waiting for approval" with no academy name anywhere (screen, API responses, emails) and every tutor API answers 403 `account_pending`.
- Given a pending request, When the admin approves it, Then the tutor can use My Schedule and gets an email; When the admin rejects it, Then the account is gone and the email can sign up again.
- An Academy Admin sees and approves only requests for their own academy (another academy's request id gives 404).
- Given a valid code, When I submit, Then I am told "Your application will be accepted or rejected based on the academy's approval."
- Sign-up and tutor invitation acceptance require a LinkedIn profile address; other links are refused; the admin sees it on the request.
- The sign-up form never offers a role, and a `role` sent to the API is ignored (always Tutor).
- Parents and students cannot sign up; they still need an invitation.

Added Day 1 (PO review of the criteria against CR-01 section 5; the lines above are unchanged):
- Rule 3: an academy code is 8 characters from `ABCDEFGHJKMNPQRSTUVWXYZ23456789`, drawn with a secure random generator and unique; sign-up accepts it in any case and with surrounding spaces.
- Rule 4: an invalid code creates nothing **and sends no email**.
- Rules 8 and 10: the code is the 6-digit OTP with the Sprint 1 expiry and resend limits; before it is entered the request is not listed for the admin and cannot be approved.
- Rule 7: `linkedin.com/in/<handle>` with or without `https://`, `www.` or a two-letter subdomain is stored as `https://www.linkedin.com/in/<handle>`; company pages, look-alike domains and other schemes are refused; the system never fetches the page.
- Rules 11 and 12: the approval email says "You can now sign in" and may name the academy; My Schedule is empty until classes are assigned. The rejection email does not name the academy.
- Rule 13 (NFR-14): the 11th sign-up attempt from one IP within an hour answers 429, wrong codes included.
- Rules 14 and 15: tutors and all other users who existed before still sign in and work with `status` active; an existing tutor without a LinkedIn profile is not blocked. An invited tutor without a valid address is not activated and the invitation link stays usable.
- FR-1.11: the admin can see the academy code and regenerate it; the old code stops working at once; requests already waiting stay.
- PO decision (contract open question 5): a new sign-up replaces an earlier one that is still pending and has not passed the OTP; old codes stop working; verified, active and invited accounts are never replaced.

## S2-01 to S2-03 and S2-10
- S2-01: a second person follows the README on a clean copy and writes down the result; the Swagger dry run is recorded.
- S2-02: `account_disabled` mid-session, 422 text, fetch timeout and Retry-After fallback each have a test; the auth pages are checked at 360 px.
- S2-03: SRS v1.1 reviewed by the PO, these criteria cover every CR-01 rule, and a second person has read the User Manual sections against the running app or marked what they could not run.
- S2-10: an Academy Admin lands in an admin menu with a route for every entry; other roles get Access denied; the dashboard shows real counts for their own academy only (screen 09) and the empty state of screen 10 when there is no active class; no invented figures; works at 360 px.
- PO decision (contract open question 4): onboarding asks for the first admin's name as well as the email.

Added Day 3 (after Javeria's second-person run of S2-03, findings M2 and M4):
- Rule 1: the form asks for Full name, Email, Password, Confirm password, LinkedIn profile and Academy code, all required. The password has 8 to 128 characters with at least one letter and one number, and the two passwords match; each failure shows under its field and creates nothing.
- An unfinished sign-up (pending, code not entered) answers 401 `invalid_credentials` at sign-in, the same text as a wrong password; signing up again replaces it.
- PO decision, Day 3 (Javeria's M1, **not built yet**): Forgot password for an unfinished sign-up shows the same screen as for everyone, sends **no** reset link, and emails "your sign-up was not finished, sign up again with your academy code" without naming the academy, within the reset mail limits. A reset never counts as the email check.

## S2-04 Platform Admin
- Only a Platform Admin can create or suspend academies; every other role gets 403.
- Suspending an academy stops sign-ins and sign-ups for it, without deleting data.
- Added Day 3: the setup command creates the Platform Admin and refuses a weak password, a bad email, a blank name or an existing address; there is no form for it.
- Added Day 3: onboarding asks academy name, currency (3 letters), tax rate (0 to 100, 2 decimals), first admin name and email; it creates the academy with a generated code and emails one Academy Admin invitation. A name already used (in any capitals) or an address that already has an account is refused and nothing is created.
- Added Day 3: the academy list shows each academy with its admin state, user count and status.

## S2-14 billing rules (PO decisions, Day 3; contract 13.3)
- A class or academy-wide fee is charged in full when an enrollment covers any day of the period; there are no part periods. An academy-wide fee is charged once per student and period.
- A student who transfers inside a period pays the old class's fee for that period and the new class's fee from the next one (same billing cycle), whether generation ran before or after the transfer. If the old class has no such fee, the new class's fee is charged.
- The due date is 14 days after issue; inactive fees, inactive classes and deactivated students get no new invoices.
- A fee that replaces a deactivated one (same class or academy-wide, same cycle) does not charge a period the old fee already invoiced to that student.
- PO decision, Day 3 (**not built yet**): inviting an address that has an open Academy Admin invitation in another academy answers 409 with the generic `email_exists` text.

## S2-08 / S2-09 Academy Admin
- An Academy Admin can only see and change data in their own academy (NFR-9).
- Deactivating a class keeps its history; a transferred student keeps their old attendance.
- An enrolment can start mid-term (screen 20) and the roster uses the date of each session, as in Sprint 1.

## S2-11 Student dashboard
- A student sees only their own attendance and classes; a parent sees only their own children (S2-17).

## S2-12 Reports
- Report numbers match the attendance rows (checked in a test computed in code, not by hand).
- An empty range shows screen 31, not an error. The CSV opens in Excel with correct columns.

## S2-12 to S2-26 (rest of the backlog; S2-12 export formats)
- S2-12: attendance, grades and revenue reports export as CSV and PDF.
- S2-13: Chrome offers to install the app.
- S2-14: running invoice generation twice for one period creates no duplicate; tax is applied to the invoice total.
- S2-15: success marks the invoice paid; failure keeps it unpaid and allows a retry; the redirect alone never marks it paid.
- S2-16: all backend tests pass on PostgreSQL and a fresh database is created by migrations only.
- S2-17: a parent with two children can switch between them and can see no other child.
- S2-18: a tutor cannot grade a class they do not teach; an out-of-range score is refused; earlier terms stay visible.
- S2-19: each message has a channel and a delivery status; a failed send is retried and visible to the admin.
- S2-20: one real email received in a real inbox, recorded in a worklog.
- S2-21: a fee or academy setting change appears with who and when, and cannot be edited or deleted.
- S2-22: only the Platform Admin sees cross-academy users and health.
- S2-23: a restart does not clear lockouts; "today" follows the academy time zone.
- S2-24: keyboard walk and contrast check recorded for every page; Playwright covers the onboarding chain.
- S2-25: the app is reachable over HTTPS with a production secret key and demo mode off.
- S2-26: submission folder holds the Sprint 2 documents and matches the repository.
