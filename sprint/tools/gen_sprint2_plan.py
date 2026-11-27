"""Write the Sprint 2 backlog (md + json), calendar, CR-01 update and acceptance criteria. Run once, at planning.

Usage (from the repository root): python sprint/tools/gen_sprint2_plan.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "sprint" / "planning" / "sprint2"
S = ROOT / "sprint" / "sprint2"
S.mkdir(parents=True, exist_ok=True)

A, J, M, Q = "Abdul Rehman Javaid", "Javeria", "Maneeha", "Qurat ul Ain"
# id, title, {owner: points}, days, depends on, references, Trello epic
T = [
    ("S2-01", "Sprint 1 close-out: Swagger dry run, README followed on a clean copy by a second person", {A: 1, J: 1}, "1", "none", "S1-15", 9),
    ("S2-02", "client.ts fixes (403 account_disabled mid-session, 422 text, fetch timeout, Retry-After fallback) and 360 px check of auth pages", {M: 3}, "2", "none", "NFR-1", 1),
    ("S2-03", "CR-01 paperwork: SRS v1.1, acceptance criteria, User Manual sections for sign-up and approval", {Q: 3}, "1", "none", "FR-1.3, FR-1.8 to FR-1.12", 1),
    ("S2-04", "Platform Admin: setup command, onboard academy (name, currency, tax rate, generated academy code) with first Academy Admin invite, list, suspend", {A: 8}, "1-3", "none", "FR-8.1, FR-1.8; screens 55, 56, 58", 8),
    ("S2-05", "Tutor sign-up API: academy code check, LinkedIn profile, OTP, pending state, no academy details before approval, no enumeration, rate limit; LinkedIn profile on tutor invitation acceptance", {J: 8}, "1-3", "S2-04 model fields", "FR-1.9, 1.10, 1.12, NFR-14", 1),
    ("S2-06", "Sign-up page, Waiting for approval page, login link, LinkedIn profile field on Accept invitation", {M: 5}, "1-3", "S2-05 contract", "FR-1.9, 1.10, 1.12", 1),
    ("S2-07", "Join requests: list, approve, reject (API) and admin page with academy code and Regenerate", {J: 3, M: 2}, "3-4", "S2-05, S2-10", "FR-1.11, 1.12", 1),
    ("S2-08", "Admin invite users screen with pending invites and resend; link a student to a class and a parent to a child", {M: 5, J: 3}, "3-5", "S2-10", "FR-1.3, 1.4; screens 09 to 11", 1),
    ("S2-09", "Admin classes: add, edit, deactivate; tutor subjects and assignment; weekly schedule; enroll and transfer (also to another academy) with dates", {Q: 6, A: 7}, "2-5", "S2-10", "FR-2.1 to 2.8; screens 12 to 21", 2),
    ("S2-10", "Admin portal shell (menu, routes), dashboard tiles, new-academy empty state", {Q: 3}, "1-2", "none", "FR-1.6; screens 09, 10", 2),
    ("S2-11", "Student dashboard: attendance history by term, grades, upcoming classes, amount owed, ended enrollments read-only", {Q: 5, M: 3}, "5-6", "S2-09, S2-18", "FR-5.2, 5.4, 5.5; screens 43, 44, 46, 47", 5),
    ("S2-12", "Reports: attendance, grades and revenue; monthly, quarterly, custom; student, class, academy; export as CSV and PDF", {Q: 8, A: 5}, "5-7", "S2-09, S2-14, S2-18", "FR-7.1 to 7.4; screens 27, 28, 31", 7),
    ("S2-13", "PWA: manifest, icons, service worker for the app shell, installable (no offline data)", {M: 4}, "7", "pages exist", "NFR-1", 5),
    ("S2-14", "Fee structures, scheduled invoice generation without duplicates, tax on the invoice total, paid/unpaid/overdue; billing package", {J: 6, A: 5}, "3-5", "S2-09", "FR-4.1 to 4.3, 4.7, NFR-7; screens 22 to 25", 4),
    ("S2-15", "Pay an invoice in test mode behind a PaymentGateway interface (FakeGateway first, then a real sandbox), failure and retry", {J: 12}, "5-7", "S2-14", "FR-4.4 to 4.6, 5.3, NFR-12; screens 48 to 51", 4),
    ("S2-16", "PostgreSQL and Alembic migrations", {A: 8}, "2-4", "none", "NFR-8, NFR-9", 9),
    ("S2-17", "Parent dashboard: each linked child, with a child selector", {M: 5}, "6-7", "S2-08 links, S2-11", "FR-5.1, 5.4", 5),
    ("S2-18", "Grades: term model, tutor grade entry with score range check, history for tutor, admin, student and parent", {A: 3, Q: 5, M: 3}, "3-5", "S2-09", "FR-3.2 to 3.5; screens 38 to 40", 3),
    ("S2-19", "Notifications: attendance alerts, fee reminders, report-ready; email plus a second channel; delivery status, retry, admin view", {J: 8, M: 3}, "5-7", "S2-14, S2-20", "FR-6.1 to 6.5, NFR-6", 6),
    ("S2-20", "Real email through Brevo with a verified sender; failure handling at invite, OTP and reset", {J: 5}, "2", "a Brevo account (owner)", "FR-6.4, NFR-6", 6),
    ("S2-21", "Audit trail for fee structure and academy setting changes, with search", {A: 5, M: 2}, "6-7", "S2-04, S2-14", "FR-8.3, 8.4, NFR-11; UC-9", 8),
    ("S2-22", "Platform Admin: users across academies and system health view", {A: 3, M: 2}, "6", "S2-04", "FR-8.1, 8.2", 8),
    ("S2-23", "Hardening: persistent lockout and rate limits, forgot-password timing, academy time zone, two-tab attendance, deactivated students", {A: 3, J: 2}, "7", "S2-16", "NFR-4, 5, 13", 9),
    ("S2-24", "Quality: accessibility, contrast, keyboard, real phone check, Playwright browser tests", {M: 3, Q: 3}, "7-8", "pages exist", "NFR-1, 2", 9),
    ("S2-25", "Deployment with HTTPS, production settings and launch checklist", {A: 5}, "7-8", "S2-16", "NFR-3", 9),
    ("S2-26", "Sprint 2 submission: user manual, test cases, test results, final records", {Q: 2, A: 1, J: 1, M: 1}, "8", "all", "course deliverables", 9),
]
pts = {t[0]: sum(t[2].values()) for t in T}
total = sum(pts.values())
load = {n: sum(t[2].get(n, 0) for t in T) for n in (A, J, M, Q)}

json.dump({"tasks": [{"id": t[0], "title": t[1], "owners": t[2], "points": pts[t[0]], "days": t[3], "depends": t[4],
                      "refs": t[5], "epic": t[6]} for t in T]}, open(S / "backlog.json", "w"), indent=1)

rows, cum = [], 0
for t in T:
    cum += pts[t[0]]
    owners = ", ".join(f"{k} {v}" for k, v in t[2].items())
    rows.append(f"| {t[0]} | {t[1]} | {owners} | {pts[t[0]]} | {cum} | {t[3]} | {t[4]} | {t[5]} |")
(P / "sprint-backlog.md").write_text(f"""# Sprint 2 backlog (Deadline 2: Sun 6 Dec 2026)

**Rule for this sprint (team decision, 26 Nov): everything left in the product backlog is Sprint 2.** There is no stretch list,
no cut line and nothing deferred. {len(T)} stories, **{total} points**, all committed. Points are first estimates.

**Sprint goal:** finish the product described in SRS v1.1: a new academy can be set up with no seed data, tutors join by
sign-up or invitation, the admin runs classes and fees, students and parents see their data and pay in test mode,
and notifications, reports, the audit trail and deployment are in place.

**Capacity warning.** Sprint 1 accepted 98 points in 10 working days (9.8 a day). This sprint has {total} points in 8 working
days, {total / 8:.1f} a day, {total / 8 / 9.8:.1f} times the earlier pace. The full scope is committed knowingly.
Report honestly in the burndown; do not mark anything Done that is not.

| ID | Story | Owners (points) | Pts | Cum. | Days | Depends on | SRS / screens |
|---|---|---|---|---|---|---|---|
""" + "\n".join(rows) + """

## Load per person
| Person | Points |
|---|---|
""" + "\n".join(f"| {k} | {v} |" for k, v in load.items()) + f"""
| **Total** | **{sum(load.values())}** |

## Order if time runs short (for sequencing only; nothing is removed)
1. S2-03 to S2-10: without them nobody can get into the system.
2. S2-14, S2-15, S2-18, S2-11, S2-12: the named Deadline 2 features and the data they need.
3. Everything else.

## Needs the owner (outside the code)
Brevo account and verified sender (S2-20), choice and keys of a payment sandbox (S2-15), second messaging channel (S2-19),
hosting for deployment (S2-25), a real phone for S2-24. Until then those stories use fakes and cannot be marked Done.
""", encoding="utf8")

(P / "calendar.md").write_text("""# Sprint 2 calendar

Sprint 2: Thu 26 Nov to Sat 5 Dec 2026, 8 working days (weekend 28 to 29 Nov off). Deadline 2: Sun 6 Dec.
The earlier draft started on Tue 24 Nov; no work was done on 24 or 25 Nov, so Day 1 is Thu 26 Nov.

| Day | Date | Ceremony | Focus |
|---|---|---|---|
| 1 | Thu 26 Nov | **Sprint planning**, then work | S2-03 CR-01 paperwork and SRS v1.1; S2-01; first slices of S2-04, S2-05, S2-06, S2-10 |
| 2 | Fri 27 Nov | Daily scrum | Finish S2-04 and S2-05 APIs; S2-02, S2-20, S2-16, S2-09 |
| 3 | Mon 30 Nov | Daily scrum | S2-06, S2-07, S2-09, S2-14, S2-18 |
| 4 | Tue 1 Dec | Daily scrum, **mid-sprint check-in** | Target: onboarding chain works with no seed data |
| 5 | Wed 2 Dec | Daily scrum | S2-08, S2-11, S2-14, S2-15 |
| 6 | Thu 3 Dec | Daily scrum, PO acceptance pass 1 | S2-12, S2-17, S2-19, S2-21, S2-22 |
| 7 | Fri 4 Dec | Daily scrum, **integration day** | S2-13, S2-23, S2-25; fresh database run by everyone |
| 8 | Sat 5 Dec | **Sprint Review and Retrospective** | S2-24, S2-26, demo |

A story is accepted only after a second person has run it and written down what they did.
""", encoding="utf8")

cr_path = P / "CR-01-tutor-signup.md"
cr = cr_path.read_text(encoding="utf8")


def rep(old, new):
    global cr
    assert old in cr, old[:60]
    cr = cr.replace(old, new)


def section(start, end, new):
    global cr
    a, b = cr.index(start), cr.index(end)
    cr = cr[:a] + new + cr[b:]


rep("| Raised | Tue 24 Nov 2026, after a discussion with the lecturer |",
    "| Raised | Tue 24 Nov 2026, after a discussion with the lecturer; updated Thu 26 Nov (LinkedIn profile, academy privacy) |")
rep("| SRS requirements affected | FR-1.3 (amended), FR-1.4 (extended), FR-1.6 (new pending state) |",
    "| SRS requirements affected | SRS v1.1: FR-1.3, FR-1.4, FR-8.1 amended; FR-1.8 to FR-1.12, NFR-14, UC-11, UC-12 new |\n"
    "| Lecturer's extra requirement | Every tutor provides a LinkedIn profile |")
section("## 3. Amended requirements", "## 4. How the whole chain", """## 3. Amended requirements
The exact wording is in `reference/Tutomax SRS v1.1.pdf` (text: `reference/SRS_text_v1.1.txt`), which replaces the
draft wording of 24 Nov. In short: FR-1.8 academy code, FR-1.9 sign-up, FR-1.10 pending and privacy,
FR-1.11 approve or reject, FR-1.12 LinkedIn profile.

""")
section("## 5. Rules for the sign-up", "## 6. New screens", """## 5. Rules for the sign-up (to build and to test)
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

""")
rep("| N3 Waiting for approval | `/pending` | A signed-in pending tutor |",
    "| N3 Waiting for approval (names no academy) | `/pending` | A signed-in pending tutor |")
cr = cr[:cr.index("## 8. Cost")] + f"""## 8. Cost
{pts['S2-03'] + pts['S2-05'] + pts['S2-06'] + pts['S2-07']} story points across S2-03, S2-05, S2-06 and S2-07, plus the academy code inside S2-04. Nothing is moved out
to make room: everything left in the product backlog is in Sprint 2.
"""
cr_path.write_text(cr, encoding="utf8")

ac_path = P / "acceptance-criteria.md"
ac = ac_path.read_text(encoding="utf8")
ac = ac.replace(", DRAFT", "")
ac = ac.replace('"That academy code is not valid. Ask your academy for the current code."',
                '"That academy code is not valid. Please check the code with your academy."')
ac = ac.replace('I see "Waiting for approval" and every',
                'I see "Waiting for approval" with no academy name anywhere (screen, API responses, emails) and every')
ac = ac.replace("- The sign-up form never offers a role",
                '- Given a valid code, When I submit, Then I am told "Your application will be accepted or rejected based on '
                "the academy's approval.\"\n- Sign-up and tutor invitation acceptance require a LinkedIn profile address; other "
                "links are refused; the admin sees it on the request.\n- The sign-up form never offers a role")
ac += """
## S2-12 to S2-26 (rest of the backlog)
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
"""
ac_path.write_text(ac, encoding="utf8")
print("total", total, load)
