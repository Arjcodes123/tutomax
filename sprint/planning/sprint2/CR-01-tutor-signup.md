# Change Request CR-01: Tutor sign-up with an academy code and admin approval

| | |
|---|---|
| Raised | Tue 24 Nov 2026, after a discussion with the lecturer; updated Thu 26 Nov (LinkedIn profile, academy privacy) |
| Raised by | Abdul Rehman Javaid (Scrum Master), for the team |
| Product Owner | Qurat ul Ain |
| Status | Approved for Sprint 2 (option A chosen by the team) |
| SRS requirements affected | SRS v1.1: FR-1.3, FR-1.4, FR-8.1 amended; FR-1.8 to FR-1.12, NFR-14, UC-11, UC-12 new; UC-1 and sections 1.2, 2.2, 2.3, 4.2, 5 updated (added 27 Nov to match the SRS version table) |
| Lecturer's extra requirement | Every tutor provides a LinkedIn profile |

## 1. Why
At the Sprint 1 review the lecturer asked how a new teacher gets into Tutomax. The honest answer was: they cannot.
Sprint 1 followed FR-1.3 exactly ("self-registration shall not be allowed"), so the only way in is an invitation,
and the invitation screen, the academy onboarding screen and the class setup screens are all Sprint 2 work. Outside
the seed data, nobody can create an account.

The lecturer wants a sign-up form for tutors. An open sign-up (anyone, no academy) breaks the multi-academy model
(FR-1.2, NFR-9): a tutor must belong to exactly one academy, and the academy must stay in control of who teaches for it.

## 2. Options considered
| Option | How it works | Verdict |
|---|---|---|
| A. Sign up with an academy code, admin approves | Tutor fills a form with the academy's join code, verifies the email, waits; the Academy Admin approves or rejects | **Chosen.** Real sign-up form, academy stays in control, reuses the Sprint 1 password rules, OTP and outbox |
| B. Sign-up creates your own academy | The person who signs up becomes the admin of a one-person academy | Rejected: mixes the admin and tutor roles in one account (FR-1.2 says one role per person) |
| C. Open sign-up, no academy | Anyone gets a tutor account | Rejected: breaks academy scoping and role-based access (FR-1.5, NFR-9) |

## 3. Amended requirements
The exact wording is in `reference/Tutomax SRS v1.1.pdf` (text: `reference/SRS_text_v1.1.txt`), which replaces the
draft wording of 24 Nov. In short: FR-1.8 academy code, FR-1.9 sign-up, FR-1.10 pending and privacy,
FR-1.11 approve or reject, FR-1.12 LinkedIn profile.

## 4. How the whole chain works after this change
```
Platform Admin (created with a setup command, not a form)
  └─ onboards an Academy + invites its first Academy Admin        (FR-8.1, screens 55, 56)
       └─ Academy Admin
            ├─ shares the academy join code with tutors            (new)
            │    └─ Tutor signs up with the code → verifies email (OTP) → PENDING → admin approves → ACTIVE
            ├─ or invites a tutor, student or parent by email       (FR-1.3, Sprint 1 API + Sprint 2 screen)
            └─ creates classes, assigns tutors, enrolls students    (FR-2.x)
                 └─ Tutor: schedule, roster, attendance             (Sprint 1, built)
                 └─ Student / Parent: own dashboard                 (Sprint 2)
```

## 5. Rules for the sign-up (to build and to test)
1. Fields: Full name, Email, Password, Confirm password, LinkedIn profile, Academy code. Password rules are the Sprint 1 rules.
2. Role is always Tutor. The form has no role field, and the API ignores any role sent to it.
3. Academy code: 8 characters drawn with a cryptographically secure random generator (Python `secrets.choice`) from the
   31-character alphabet `ABCDEFGHJKMNPQRSTUVWXYZ23456789` (no 0, O, 1, I, L), unique in the database (retry on collision),
   accepted in any case, surrounding spaces ignored. Assigned when the academy is onboarded.
4. A wrong, replaced or suspended academy's code gives the same message: "That academy code is not valid. Please check the
   code with your academy." Nothing is created and no email is sent.
5. A valid code: the screen says "Your application will be accepted or rejected based on the academy's approval."
6. **Privacy:** before approval no screen, API response or email shows the academy's name, id or any other detail. This
   includes the OTP email, the sign-up response, `/api/auth/me` for a pending user and the waiting screen.
7. LinkedIn profile is required. Accept `linkedin.com/in/<handle>` with or without `https://` or `www.` (and two-letter
   country subdomains such as `pk.`); store it as `https://www.linkedin.com/in/<handle>`. Reject company pages,
   look-alike domains and other schemes. The system never fetches the page.
8. The email is checked with the existing 6-digit OTP (10 minutes, resend limits as in Sprint 1).
9. Email already registered: the response looks exactly like a successful sign-up. The owner gets a notice email.
10. After the OTP the account is **pending**. Every tutor API answers 403 `account_pending`.
11. Approve: active, email "You can now sign in" (it may name the academy), My Schedule is empty until classes are assigned.
12. Reject: the pending account is deleted (the email can be used again); a neutral email that does not name the academy.
13. Rate limit: 10 sign-up attempts per hour per IP, counting wrong codes.
14. Invited tutors also give a LinkedIn profile on Accept invitation. Existing tutors keep working with an empty value.
15. Existing users are unaffected: the new `status` column defaults to `active`.

Known trade-off: telling someone a code is valid confirms that the code belongs to some academy. It reveals nothing
about which one, and rule 13 plus the 31^8 (about 853 billion) code space make guessing impractical.

## 6. New screens (no wireframe exists; built in the style of screens 01 and 05)
| Screen | Route | Who |
|---|---|---|
| N1 Sign up as a tutor | `/signup` | Public, linked from the login page |
| N2 Check your email (OTP) | `/verify-otp` (existing screen, reused) | Public |
| N3 Waiting for approval (names no academy) | `/pending` | A signed-in pending tutor |
| N4 Join requests + academy code | `/admin/join-requests` | Academy Admin |

## 7. What else must change
- Login page: replace "No self sign-up: accounts are created only by an Academy Admin invitation..." with a
  "Teacher? Sign up with your academy code" link.
- Sprint 1 acceptance criterion "No self-registration exists anywhere (FR-1.3)" is replaced by the rules in section 5.
- User Manual section 2.1 "Accounts are invitation-only" is rewritten, and a new section covers sign-up and approval.
- Test inventory: new cases for every rule in section 5.

## 8. Cost
21 story points across S2-03, S2-05, S2-06 and S2-07, plus the academy code inside S2-04. Nothing is moved out
to make room: everything left in the product backlog is in Sprint 2.
