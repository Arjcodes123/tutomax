# Sprint 1 Review meeting, transcript (Sat 14 Nov 2026, afternoon)

Scribe notes. Present: Abdul Rehman Javaid (Scrum Master, backend lead), Javeria (Developer, integrations lead), Maneeha (Developer, frontend lead),
Qurat ul Ain (Product Owner, teacher side), and the course lecturer as the stakeholder. Setup as agreed in the morning check: one browser profile,
`localhost` only, one backend restarted right before the demo, seeded for 12 Nov (`TUTOMAX_DEMO_TODAY=2026-11-12`, `.\dev.cmd -Reset`), sign out between users.
Sources for every number below: `po-acceptance-final.md`, `sprint-review-prep.md`, `integration-report-day09.md`, `burndown.md` and the Day 10 worklogs.

---

## 1. Opening (Abdul Rehman Javaid)

**Abdul Rehman Javaid:** Okay, can everyone see the screen? Good. Thank you for coming on a Saturday, sir. I am Abdul Rehman Javaid, Scrum Master and also backend lead, so I will
talk first and then keep time. Sprint 1 goal, as written in the backlog: every role can log in, activate an invited account, verify with an OTP and
recover a forgotten password, and a Tutor lands on a working dashboard that shows schedule and roster.

**Abdul Rehman Javaid:** One thing before the demo. There is no self-registration in this product. That is on purpose, it is FR-1.3 in the SRS. So our "Signup"
is accepting an invitation, setting a password, and then verifying the email with an OTP. Javeria will show that part.

**Abdul Rehman Javaid:** And two words we use all the time: "built" and "accepted" are different columns for us. A story is counted only when the Definition of Done
is met, and that includes a second person who ran it and wrote it down. Qurat ul Ain will give the accepted numbers at the end. Ten minutes of demo,
then questions. Part 1.

**Abdul Rehman Javaid:** This is the login page. I type the right email for Sana, wrong password. "Incorrect email or password. Please try again." Now an email that
does not exist at all. Same text. So nobody can use the form to find out who has an account.

**Lecturer:** Is the password stored in plain form anywhere?

**Abdul Rehman Javaid:** No, argon2 hashes. The session is a JWT in an HttpOnly cookie, so JavaScript on the page cannot read it. Idle expiry is 30 minutes, and five
wrong tries lock the account. I will not do five wrong tries live, I do not want to wait fifteen minutes with you watching me.

**Lecturer:** *(laughs)* Please do not.

**Abdul Rehman Javaid:** Now the server side checks. Sana is a tutor. I log in as Sana and open Imran's session, number 24 in the URL. "You're not assigned to this class."
That is a 403 from the server, not a hidden button. Every tutor endpoint has a test for it. A session from another academy answers 404, so you cannot even
tell it exists.

**Abdul Rehman Javaid:** This is Swagger at `/docs`, 18 operations, and the API contract is v0.6 in `docs/api-contract.md`. I log in as the admin with the real Try it out
button. 200. Now the invitation. I will click Execute on the pre-filled example body first, because I want to show you the trap: 422, "Enter a valid email
address." The example even says `academy_admin` as role, which is not allowed. So we replaced the body with the checklist JSON. *(clicks)* Hmm, nothing happened.

**Javeria:** The layout jumps after the 422 panel. Click again.

**Abdul Rehman Javaid:** Yes, same thing happened this morning. 201, id 1, role tutor, expires in 8 days. And only one invitation exists, I checked. I added a line about this
trap to the demo checklist. That is also why admin invitations are an API call today: there is no admin screen until Sprint 2.

---

## 2. Javeria's part (invitation, OTP, forgot and reset, email)

**Javeria:** Hi sir. I will say first: no admin UI for invitations yet, so the invite came from Swagger and I open the link from the outbox file. In dev there is
no real email. A `ConsoleEmailBackend` writes a JSON file into `outbox/`, and that is also how the tests read the OTP.

**Javeria:** The link opens "You're invited" and shows name, academy and role, read only. Weak password: "Must be at least 8 characters." Different passwords:
"Passwords do not match." The request body of accept has no role and no academy field, so nobody can make themselves an admin by editing the request.

**Javeria:** Good password now. The account exists, but if I try to log in at this moment I get 403 `email_not_verified`. That is the OTP step. I type a wrong code:
"4 attempts left". Five wrong codes lock it. The Resend button appears after the 60 second countdown. Right code from the outbox file...

**Qurat ul Ain:** Say "Hello, New Tutor" out loud, people like it.

**Javeria:** "Hello, New Tutor", and an empty dashboard, because a new tutor has no classes. Now I open the same invite link again: "This invitation isn't valid".
One-time use. And, small detail I found during rehearsal: a second invite to the same email gives 201 and kills the old link. We first wrote 409 in the checklist,
and that was wrong, Abdul Rehman Javaid corrected the text.

**Javeria:** Forgot password. I type an email, any email, and the message is neutral: "If an account exists for ... It works for 24 hours." Same text if it exists or not.
Link from the outbox: "Set a new password", then "Password updated". Same link again: refused. Old password gives 401, new password works.

**Lecturer:** What happens if the mail service is down?

**Javeria:** There is a `send_safe` wrapper. A mail outage never gives a 500 on invite, accept, resend or forgot. Five tests for it. The Brevo adapter exists,
18 tests, but only against mocks. I never called Brevo for real, so please treat it as a spike. It is outside the acceptance and outside the burndown.

**Javeria:** The hardening story, S1-16, is per-IP limits (forgot 10 per hour, resend 10 per hour, OTP verify 20), the OTP lock, name length rules, HTML in a name
stored as text, and a platform admin cannot be invited or invite. I clicked the 429 text on Day 9: "Too many requests. Try again in 60 minutes." It is a bit wordy.
Also my Sprint 2 notes are in `docs/sprint2-integration-notes.md`. That is a plan, not a promise, and the gateway details in it are from memory.

---

## 3. Maneeha's part (app shell, auth pages, accessibility)

**Maneeha:** Salaam everyone. I do the frontend: one shell, one design system, so the card, buttons, inputs, error banner and the demo-date banner are the same
on every page. I am logged out now and I type `/teacher/dashboard` in the address bar. It sends me to `/login`. Protected routes.

**Maneeha:** If I log in as a student and go to a teacher URL, I get the Access denied page, that is screen 08. Now role landing: tutor goes to the real teacher
dashboard. Admin goes to this page, "Coming in Sprint 2", with name and academy. I want to be clear: only the tutor portal is real. The other four roles can log in,
but they land on placeholders.

**Lecturer:** Is it usable on a phone?

**Maneeha:** Honest answer: we measured at 360 px and 390 px, in iframes, with no horizontal overflow. But Chrome window resize does not work in our setup, and nobody
has a real phone test. So "mobile layout checked in a desktop browser", not "mobile ready". Also I never clicked the auth pages at 360 px.

**Maneeha:** Accessibility. Every focus stop has a 2 px indigo outline. I did real Tab and Shift+Tab walks in Chrome on login and attendance, and on invite, OTP, forgot, reset
and invalid-invite pages. No keyboard trap, Enter submits, focus goes to the first field or to the confirmation panel. Small links are at least 24 px high. Axe checks run inside the tests.
What I did not do: no screen reader, no contrast tool, no real phone.

**Lecturer:** Why no Playwright? I thought the story mentioned browser tests.

**Maneeha:** The story allowed Vitest, React Testing Library and axe plus hand runs in Chrome, and that is what we did. 65 tests, three files, `tsc` clean, build passes with 51 modules.
I do not run the suite live, it takes 22 seconds here but I do not want to lose you. I show today's numbers.

**Javeria:** And Maneeha parked my `client.ts` findings for Sprint 2, `account_disabled` in the middle of a session and so on. That was the right call before the freeze.

**Maneeha:** Yes, they are first on my Sprint 2 list. Sorry again.

---

## 4. Qurat ul Ain's part (teacher dashboard, attendance, PO close)

**Qurat ul Ain:** Hello sir. I am the PO but I also built the teacher side. Part 5. I log in as Sana, URL has `?today=2026-11-12`, because the seed data is week based and the demo clock only works
with demo mode on. Four tiles: 1, 7, 3, 8. The Monday to Friday week grid. Next session is Math 101 on Thursday 12 Nov. I open session 6, the roster has seven students. Fatima Zahra shows "Upcoming",
because her enrollment starts mid-term. Ended enrollments show "Ended". That is FR-2.5.

**Qurat ul Ain:** This is the phone view in a 360 px frame, stacked day list. And I say it plainly: all of this is seed data. Nobody can create a class until the admin dashboard exists in Sprint 2.

**Qurat ul Ain:** Part 6, attendance, FR-3.1. Session 4. Everyone is Present by default, that is NFR-2, simple entry. I mark two Absent. "4 present, 2 absent". Submit. "Attendance Saved", 4 and 2.
Then "Correct marks", it tells me the sheet was already submitted, I change one, save. Now it is 5 present, 1 absent, and the old values stay in an `attendance_history` table, that is FR-3.4.

**Qurat ul Ain:** Imran's class, session 24: "You're not assigned to this class." FR-3.3. And Friday's session: "has not happened yet", sheet locked.

**Lecturer:** Good. Questions now? Let me start with traceability. Take the login. Where is it in the SRS and where is the evidence?

---

## 5. Questions and answers

**Lecturer:** Show me the line from SRS to story to test. Start with FR-1.1.

**Qurat ul Ain:** FR-1.1 login and reset is S1-03, S1-06, S1-07, S1-10 and S1-11. Evidence is backend tests, Abdul Rehman Javaid's real browser runs, Javeria's end to end test, and the Chrome idle-expiry run on Day 7.
FR-1.2 five roles is S1-02 and S1-12, the models and the seed. FR-1.3, no self-registration, is S1-05. FR-1.5 role-based access is S1-03 and S1-13, with a 403 test for every tutor endpoint.

**Lecturer:** And FR-1.4, the invitation attaches academy and role?

**Qurat ul Ain:** First half yes, tested. The second half, attaching a student or parent to the correct class or child, is not built. It is on the Sprint 2 list as K9. We keep a line in the prep file called "NOT covered":
FR-2.1 to 2.4, FR-2.8, FR-3.2 grades, FR-4 to FR-8 entirely, and NFR-5 to NFR-11 only partly.

**Lecturer:** Fine. Now explain to me why invitation-only. A school might want parents to sign up themselves.

**Abdul Rehman Javaid:** The SRS says no, in FR-1.3. A parent could register against any child if the system let strangers in. With an invitation the admin decides who belongs to which academy and role, and the account arrives
already attached to that academy. That also makes the academy checks (FR-2.6, FR-2.7) simple: the role and academy come from the invitation, never from the user.

**Javeria:** And the cost is what you saw today. Somebody must create the invite, and we have no screen for it yet. That is the first big item in Sprint 2.

**Lecturer:** Now Scrum itself. Who is the Product Owner, who is the Scrum Master?

**Qurat ul Ain:** I am the PO, Abdul Rehman Javaid is Scrum Master. Maneeha and Javeria are developers. Everyone codes, because a team of four students has no dedicated roles.

**Lecturer:** Is it not a conflict that the PO accepts her own work?

**Qurat ul Ain:** Yes, I noticed it. So my rule: I do not accept my own stories alone. S1-17 attendance is mine, and it stayed open until Maneeha and Javeria wrote what they had run. S1-14 as well.

**Lecturer:** Which events did you hold?

**Abdul Rehman Javaid:** Sprint planning, the daily scrum, a mid-sprint check-in on Day 5, and now the review and the retrospective. To be honest, our standups are written files, not spoken.
We still answered each other's questions in them every day, but I would not call it the same as five minutes in a room.

**Lecturer:** Why was scope added during the sprint? That is normally a red flag.

**Qurat ul Ain:** On Day 4 we were far ahead of the burndown. I added S1-16 to S1-19, 23 points, so scope went from 80 to 103. It was hardening, tests, dev tooling and one SRS feature, attendance. I did not touch the Sprint Goal,
and I wrote down what I refused: grades, other dashboards, PWA, payments. The burndown shows the 103 baseline, so the chart stays honest.

**Lecturer:** What is your Definition of Done?

**Abdul Rehman Javaid:** In PROTOCOL.md: code run, tests pass, build passes, page checked against its wireframe, matches the SRS, no secrets, worklog note, nobody else's work broken, plus peer review. And the second person must have run it.

**Lecturer:** Your burndown went up once.

**Abdul Rehman Javaid:** Day 3, from 31 to 42. The stale `tutomax.db` and port clashes cost people time, and reviews created rework. Not new scope. On Day 5 we also found S1-09, 5 points, was in nobody's state file, so I corrected that at the mid-sprint check-in.

**Lecturer:** One more. The increment: can I run it?

**Abdul Rehman Javaid:** Locally, with `dev.cmd`. It is not deployed.

---

## 6. The PO's acceptance, story by story

**Qurat ul Ain:** Now the part I take seriously. Final pass is in `po-acceptance-final.md`. Rule: ACCEPT only when every scenario is evidenced and the Definition of Done is met, including a second person's written line.

| Story | Pts | PO decision | Remark (from the report) |
|---|---|---|---|
| S1-01 Repo skeleton | 3 | ACCEPT | clean-copy walk by Abdul Rehman Javaid |
| S1-02 DB models | 5 | ACCEPT | PostgreSQL never run |
| S1-03 Auth API | 8 | ACCEPT | idle expiry seen in Chrome Day 7 |
| S1-04 API contract | 2 | ACCEPT | v0.6 |
| S1-05 Invitation and accept | 5 | ACCEPT | two browser runs |
| S1-06 OTP | 5 | ACCEPT | wrong code, lock, countdown, Resend |
| S1-07 Forgot / reset | 5 | ACCEPT | Abdul Rehman Javaid and Javeria in browser |
| S1-08 Email service | 3 | ACCEPT | Brevo stays outside the acceptance |
| S1-09 Frontend shell | 5 | ACCEPT | Javeria and my Day 7 run |
| S1-10 Login and error pages | 5 | ACCEPT | screens 01, 02, 07, 08 |
| S1-11 Invite, OTP, forgot, reset pages | 8 | ACCEPT (was REJECT on Day 7) | hourly 429 text and 360 px not clicked then |
| S1-12 Models and seed | 5 | ACCEPT | two fresh DBs seeded |
| S1-13 Tutor API | 8 | ACCEPT | |
| S1-14 Teacher dashboard UI | 8 | ACCEPT (was REJECT) | Maneeha's 360 px line; 19 px link fixed, 24 px measured |
| S1-15 End-to-end and docs | 5 | decision below | |
| S1-16 Security hardening | 5 | ACCEPT | |
| S1-17 Attendance entry | 8 | ACCEPT (was REJECT, not yet) | Maneeha and Javeria lines after my Day 8 change |
| S1-18 Browser tests, a11y, mobile | 5 | ACCEPT (was REJECT) | gaps stay in the review |
| S1-19 Dev DB lifecycle | 5 | ACCEPT | real Ctrl+C and `-Reload` not covered |

**Qurat ul Ain:** Seventeen of the eighteen are the same as this morning's report: 98 of 103 points. The last one is S1-15, end-to-end and docs, 5 points. This morning I did not accept it, because Abdul Rehman Javaid had not
written Done. Since then Abdul Rehman Javaid set it Done, after the Swagger dry run, and he wrote down what is still thin. Let me read his three thin spots, because I will not accept without them on record:
the README was followed on a clean copy only by Abdul Rehman Javaid, no second person; there was no literal git clone, there is no git repo; and Javeria did not do the 390 px list or "Correct marks".

**Abdul Rehman Javaid:** Also her run had some scripted logins. All in my worklog.

**Qurat ul Ain:** I weighed it. The scenario "walk the demo script, invite, activate, OTP, login, dashboard, logout, forgot, reset all work" is evidenced by two people, and now the Swagger buttons are clicked too. What is missing is
closure evidence for a documentation story, not a defect. The owner has closed it, which was my condition. **I accept S1-15, with those thin spots recorded.** The Sprint 2 close-out stays: someone other than Abdul Rehman Javaid follows the README, and a fresh clone once a repo exists.

**Qurat ul Ain:** That makes **103 of 103 points accepted, 19 of 19 stories.** The history was 69 on Day 7, 90 on Day 9, 98 this morning, 103 now. I have to be careful with words: 103 does not mean perfect. It means each story met our Definition of Done,
and the gaps are written down. The original 80 points: all accepted. The stretch 23 points: all accepted.

**Qurat ul Ain:** **Sprint Goal: MET.** Every role can log in, with real redirects, but only the tutor has a real portal. An invited person can activate, verify and reset. A tutor lands on a working dashboard. What I do not claim: a deployed system, or anything real for the other four portals.

**Lecturer:** Thank you, I appreciate that you did not round it up quietly. Please update the README status line, it still says 98.

**Abdul Rehman Javaid:** Yes, it says "98 of 103 per the PO, S1-15 pending her decision". I will change it to 103 today.

---

## 7. What nobody verified (said aloud, as promised)

**Qurat ul Ain:** Before we close, the "not verified" list, so you hear it from us and not from a bug later.

- **No real phone.** Every narrow-screen check is a 360 px or 390 px iframe in desktop Chrome.
- **No screen reader**, and no contrast check with a tool. Axe in the tests and hand Tab walks only.
- **No git repository.** That is why there was no literal clone of the README and the new `.gitignore` was never run through `git status`.
- **Brevo not tested live.** The adapter was tested with mocks only. Email in this sprint means outbox files.
- Also: PostgreSQL never run, truly parallel submits never tried, the hourly 429 text only in a browser for Javeria's run, auth pages at 360 px not clicked, attendance pages at 360 px not run after the Day 8 change.

**Abdul Rehman Javaid:** And the limitations list from the README, short. Lockout and rate-limit counters are in memory, so a restart clears them. All dev backends share one public dev secret key and the cookie belongs to the host, not to the port,
so several people on `localhost` log each other out. It happened to me twice. Not an app bug in production, but we documented it and did not fix it.

**Javeria:** And there is a tiny timing difference on password reset between known and unknown emails, 30 ms against 10 ms. Low item, on the list.

**Lecturer:** Good. Final numbers once more?

**Qurat ul Ain:** 103 points planned and accepted, 19 stories, 209 backend tests and 65 frontend tests passing, build OK, ten working days.

**Abdul Rehman Javaid:** Thank you, sir. Review closed. Ten minutes break, then the retrospective, teammates only. Delete `tutomax.db` and the outbox files before anyone zips the folder.

**Maneeha:** Chai?

**Javeria:** Please.

*End of Sprint Review.*
