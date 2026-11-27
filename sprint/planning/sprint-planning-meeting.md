# Sprint 1 Planning Meeting

**Date:** Tuesday 3 November 2026, 09:00 to 09:45 (45 minutes)
**Where:** Library group study room 3, plus a shared screen
**Scribe:** minutes taken live, lightly tidied afterwards

## Attendees

| Name | Role |
|---|---|
| Abdul Rehman Javaid | Scrum Master, Backend and Database Lead |
| Javeria | Developer, Integrations Lead |
| Maneeha | Developer, Frontend Lead |
| Qurat ul Ain | Product Owner, Full-stack (teacher side) |

## Agenda

1. Sprint goal
2. Scope check against the SRS
3. Technical decisions
4. Estimation (planning poker)
5. Task owners
6. Risks and capacity
7. Definition of Done and daily scrum

## Proposed sprint goal

Every role can log in, activate an invited account, verify with OTP and recover a forgotten password, and a Tutor lands on a working dashboard showing their schedule and roster.

---

## Transcript

**Abdul Rehman Javaid:** Okay, good morning everyone. Let's start, chai can wait. This is Sprint 1 planning, ten working days, today to Friday 14th. Deadline 1 is login, signup, OTP, forgot password and the teacher dashboard. Qurat ul Ain, you're PO, do you want to say the goal first?

**Qurat ul Ain:** Sure. My draft is: every role can log in, activate an invited account, verify with OTP and recover a forgotten password, and a tutor lands on a working dashboard with their schedule and roster. Short enough to remember, long enough to be testable.

**Maneeha:** "Every role" means all five? Including Platform Admin?

**Qurat ul Ain:** Login works for all roles, yes, because it is one auth system. But the dashboard we build is only the teacher one. Student and Admin dashboards are Sprint 2.

**Javeria:** Fine by me. I like that it says "invited account", it keeps us honest.

**Abdul Rehman Javaid:** Anyone want to change the wording? No? Then the sprint goal is agreed as Qurat ul Ain read it. I'm putting it at the top of the backlog.

**Abdul Rehman Javaid:** Next, the scope. Quick thing before we estimate. The deadline sheet says "Signup". Javeria, you've read the SRS section 3.1 more than me.

**Javeria:** Yes, and that is the catch. FR-1.3 says only an Academy Admin can invite tutors, parents and students, and, quote, "self-registration shall not be allowed". So there is no public signup form at all.

**Maneeha:** Wait, so my screens 05 and 06 are not a "Create account" page?

**Javeria:** No. Screen 05 is accept invitation, you open the emailed link, set a password, then verify your email with an OTP. UC-1 says the same: admin enters name, email, role, system sends a link, invitee sets a password, account is created under the admin's academy.

**Maneeha:** Okay, so "Signup" is just the name on the deadline sheet. Theek hai. I was about to design a big "Register" button on the login page.

**Abdul Rehman Javaid:** Please don't, the examiner will have a heart attack. Qurat ul Ain, as PO, can you confirm this officially?

**Qurat ul Ain:** Confirmed. Signup in Sprint 1 means invitation-based activation. No self-registration anywhere, not even a hidden route. Acceptance criterion one is exactly that flow: invited tutor opens the link, sets a password, enters the OTP, lands on the teacher dashboard. If someone can register without an invite, the story is failed.

**Javeria:** And FR-1.4, the invite carries academy and role, so the user never picks either. Good, less to validate.

**Abdul Rehman Javaid:** One more thing from UC-1: if the link is expired or already used, the system rejects it and the admin can resend. So the expired-invite screen is in scope.

**Maneeha:** Noted, that is in S1-11 already.

**Abdul Rehman Javaid:** Good. Now the two technical decisions, because they block my models. PROTOCOL already fixes the stack, but let's say out loud why so nobody reopens it on Wednesday. First, database. Javeria, I think you wanted Postgres from day one?

**Javeria:** I did. We will deploy on Postgres eventually, so why not start there? Fewer surprises later.

**Abdul Rehman Javaid:** Fair point, but think about our laptops. Postgres means everyone installs it, sets a password, fights a port. SQLite is one file, `tutomax.db`, and pytest can create a fresh database in a second.

**Javeria:** Hmm. True, I had a Postgres service that refused to start for two days last semester.

**Qurat ul Ain:** Same. And I need the seed data on my machine tomorrow, not after a setup session.

**Abdul Rehman Javaid:** So the decision is SQLite in dev, but written so it can move to Postgres. SQLAlchemy 2, no SQLite-only tricks, no raw SQL strings, and I use proper types and constraints. When we deploy, it is a connection string change plus a migration check.

**Javeria:** Okay, I'm convinced. I will just keep my queries boring.

**Abdul Rehman Javaid:** Boring is the goal. Second decision: JWT in an HttpOnly cookie versus server-side sessions. Maneeha, your view?

**Maneeha:** Honestly server sessions feel simpler. Store a session id, delete it on logout, done. JWT looks like more moving parts.

**Abdul Rehman Javaid:** Server sessions are easier to revoke, yes. But we would need a session table and a lookup on every request, and the SRS wants inactivity timeout and a stateless-ish API later for the PWA.

**Javeria:** And the token being in an HttpOnly cookie means JavaScript cannot read it, so XSS cannot steal it. That is the part the SRS security section cares about.

**Maneeha:** Okay but then logout: you cannot "delete" a JWT.

**Abdul Rehman Javaid:** Correct, so logout clears the cookie, and the token has a short expiry. For inactivity timeout I refresh the cookie on activity and reject a token whose last-activity stamp is too old. The Session settings model I planned covers that.

**Qurat ul Ain:** From the acceptance side I only need: cookie is HttpOnly, idle sessions expire, argon2 for passwords. Either design satisfies it.

**Abdul Rehman Javaid:** Then PROTOCOL wins. Decision: PyJWT in an HttpOnly cookie, argon2-cffi for hashing. Maneeha, one practical thing for you, the browser sends the cookie automatically through the Vite proxy, so the API client just needs credentials included and no token handling in React.

**Maneeha:** That actually makes my life easier. No localStorage. Done, I'm good.

**Abdul Rehman Javaid:** Great. Estimation. We use planning poker, Fibonacci cards: 1, 2, 3, 5, 8, 13. Everyone reveals together, no peeking. I'll read each task. S1-01, repo skeleton, app factory, config, run and test commands.

**Javeria:** Three.

**Maneeha:** Three.

**Qurat ul Ain:** Three.

**Abdul Rehman Javaid:** And I say three. Easy, three points.

**Abdul Rehman Javaid:** S1-02, DB models: Academy, User with five roles, Invitation, OtpCode, PasswordResetToken, session settings. Cards.

**Javeria:** Five.

**Maneeha:** Five.

**Qurat ul Ain:** Five.

**Abdul Rehman Javaid:** Five from me too. Five points. That was suspiciously smooth.

**Qurat ul Ain:** Enjoy it, it won't last.

**Abdul Rehman Javaid:** S1-03, the auth API. Login, logout, `/me`, cookie, argon2, the RBAC dependency, inactivity timeout. Reveal.

**Javeria:** Eight.

**Maneeha:** Five.

**Qurat ul Ain:** Eight.

**Abdul Rehman Javaid:** I had eight as well. Maneeha, you're the low card, why five?

**Maneeha:** Because login is basically one endpoint? Check the password, set a cookie. How long can that take?

**Abdul Rehman Javaid:** The endpoint, an afternoon. But RBAC, the timeout logic, the exact wireframe error text, and tests for each of those. Also everything else depends on this dependency, so it needs to be solid.

**Javeria:** And the cookie flags. SameSite, secure in prod, path. Those always take longer than you think.

**Maneeha:** Okay, when you list it like that, yaar, eight is fair. I was only counting the happy path.

**Abdul Rehman Javaid:** Re-vote? Everyone on eight? Yes. S1-03 is eight points.

**Abdul Rehman Javaid:** S1-04, the API contract doc. I publish `docs/api-contract.md` today.

**Javeria:** Two.

**Maneeha:** Two.

**Qurat ul Ain:** Two. It is writing, no code.

**Abdul Rehman Javaid:** Two. But it is the most important two points of the sprint, so please read it when it lands.

**Abdul Rehman Javaid:** S1-05, invitation create and accept-invite API. Javeria.

**Javeria:** Five from me.

**Maneeha:** Five.

**Qurat ul Ain:** Five.

**Abdul Rehman Javaid:** Five. S1-06, OTP: generate, send through the email service, verify, resend limits, expiry.

**Javeria:** Five.

**Maneeha:** Five.

**Qurat ul Ain:** Five.

**Abdul Rehman Javaid:** Five. S1-07, forgot and reset password, 24-hour token, one-time use.

**Javeria:** Five. The token handling and "already used" cases are fiddly.

**Maneeha:** Five.

**Qurat ul Ain:** Five.

**Abdul Rehman Javaid:** Five from me. S1-08, email service abstraction with console backend writing to the outbox, Brevo stub.

**Javeria:** Three.

**Maneeha:** Three.

**Qurat ul Ain:** Three.

**Abdul Rehman Javaid:** Three. So Javeria carries 5, 5, 5, 3, that's eighteen. S1-09, frontend shell: Vite, TypeScript, Tailwind, router, layout, tokens, API client, auth context, protected routes.

**Maneeha:** Five.

**Javeria:** Five.

**Qurat ul Ain:** Five.

**Abdul Rehman Javaid:** Five. S1-10, login, invalid credentials, session expired, access denied.

**Maneeha:** Five.

**Javeria:** Five.

**Qurat ul Ain:** Five, but that is only with the contract in hand.

**Abdul Rehman Javaid:** Noted, I'll come back to that in risks. Five points. S1-11, accept invitation, OTP, forgot, reset and expired-invite pages and flows. This is Maneeha's big one.

**Maneeha:** Thirteen. Sorry. That is four screens, form validation, OTP input with resend timer, three different error states.

**Javeria:** Eight.

**Qurat ul Ain:** Eight.

**Abdul Rehman Javaid:** I have eight. Maneeha, you are alone at thirteen. Convince us.

**Maneeha:** Okay. Screens 03, 04, 05, 06, each with an empty state, a loading state and an error state. And all of them depend on three APIs that don't exist yet.

**Qurat ul Ain:** But once you have the form components and the design system from S1-09, the pages reuse the same inputs and buttons. Screens 03 and 04 are almost the same page.

**Javeria:** And I will give you mock responses early, so you can build against them. The outbox will hold the OTP for testing.

**Maneeha:** Hmm. If the shell is good and you really do hand me mocks, then eight is possible. Tight, though.

**Abdul Rehman Javaid:** Then we say eight and watch it at the daily scrum. If it is going badly by Thursday we cut scope, not sleep. Agreed?

**Maneeha:** Agreed. Eight. But I am writing "told you so" in my notes if it goes wrong.

**Abdul Rehman Javaid:** Fair. S1-11 is eight points.

**Abdul Rehman Javaid:** S1-12, Class, Session and Enrollment models plus seed data. Qurat ul Ain.

**Qurat ul Ain:** Five.

**Javeria:** Five.

**Maneeha:** Five.

**Abdul Rehman Javaid:** Five. S1-13, tutor API: my schedule for the week, session detail with roster, dashboard summary, tutor-only and academy-scoped.

**Qurat ul Ain:** Eight.

**Javeria:** Five.

**Maneeha:** Eight.

**Abdul Rehman Javaid:** I say eight. Javeria, why five?

**Javeria:** Three endpoints, how bad can it be?

**Qurat ul Ain:** The scoping is the bad part. Acceptance criterion three: a tutor cannot open another tutor's class or another academy's data, and every endpoint needs a test that proves the 403.

**Javeria:** Ah, right, the negative tests. I forgot the access denied cases. Eight.

**Abdul Rehman Javaid:** Eight points. S1-14, teacher dashboard UI, weekly schedule, session detail with roster, mobile view, screens 33, 34, 41.

**Qurat ul Ain:** Eight.

**Maneeha:** Eight.

**Javeria:** Eight.

**Abdul Rehman Javaid:** Eight from me too. And finally S1-15, end-to-end check, bug fixing, README run guide, demo script. All of us, I lead.

**Qurat ul Ain:** Five.

**Javeria:** Five.

**Maneeha:** Five.

**Abdul Rehman Javaid:** Five. Let me add it up on my phone. Calculator, not mental maths, as per our rules. 3, 5, 8, 2, 5, 5, 5, 3, 5, 5, 8, 5, 8, 8, 5. That's 80. Same as the sprint capacity.

**Qurat ul Ain:** About eight points a day across the team at full strength, so ten days, minus the days where people are away. It is tight.

**Abdul Rehman Javaid:** Which brings us to owners. By the backlog: I take S1-01, 02, 03 and 04, that's eighteen points. Javeria has S1-05 to S1-08, also eighteen. Maneeha has S1-09, 10, 11, eighteen. Qurat ul Ain has S1-12, 13, 14, twenty-one. S1-15 is shared and I lead it.

**Qurat ul Ain:** I am the heaviest, but also the PO, so I will protect my own time for acceptance on Thursday.

**Maneeha:** Do you want me to take part of the dashboard CSS if I finish early?

**Qurat ul Ain:** Yes please, but only after S1-11. I'd rather you finish your own work first.

**Abdul Rehman Javaid:** Good. Now risks. I will list what I see and you add. One: frontend waiting on the API contract. Maneeha, S1-10 depends on S1-04 and S1-03, and S1-11 depends on Javeria's three APIs.

**Maneeha:** Yes. If the contract is vague, I will build the wrong request shapes and we will find out on integration day. That is the nightmare.

**Abdul Rehman Javaid:** So I publish the contract draft today, Day 1, even if the response bodies are not final. And you use mocks until the real endpoints exist.

**Javeria:** I will also commit sample JSON for invite, OTP and reset responses, so Maneeha does not have to guess.

**Abdul Rehman Javaid:** Two: the teacher dashboard depends on the models. S1-13 needs S1-12 and S1-03, and S1-14 needs S1-13. Qurat ul Ain, you are at the end of a chain.

**Qurat ul Ain:** I know. I can't query tutors and sessions until the models exist, and I need your User model and the RBAC dependency. My plan is to start on S1-12 as soon as S1-02 is merged, and I'll write the seed script against the schema, not waiting for login.

**Abdul Rehman Javaid:** I will push S1-02 first thing, today if possible, so the chain starts moving. Three: reduced days. Look at the calendar. Wednesday the 5th, Qurat ul Ain is at 50 percent, lab test in the afternoon.

**Qurat ul Ain:** Yes, sorry, I'll make it up on Thursday morning.

**Javeria:** Friday the 7th I am at 50 percent, Friday prayers and a family event. Also the mid-sprint check-in is that day, so I will join, but I won't be able to code much.

**Abdul Rehman Javaid:** Noted. Tuesday the 11th I am at 50 percent, I have another course assignment due. That is also in the middle of my own auth work, so it must be mostly done by Monday.

**Maneeha:** And Wednesday the 12th I am at 50 percent, I have a presentation to prepare. That is the day before integration day, so I will push my pages before it.

**Qurat ul Ain:** Nice, everyone has their own bad day, at least it is fair.

**Abdul Rehman Javaid:** One more risk: Thursday 13th is integration day and code freeze at the end of it. Anything not merged by then is not in the demo.

**Javeria:** So no heroic Friday morning changes.

**Abdul Rehman Javaid:** Friday morning is for fixes only, then the demo and retrospective in the afternoon.

**Abdul Rehman Javaid:** Last thing. Definition of Done. I'll read the one from PROTOCOL and you shout if you disagree. Code works and has been run. Tests exist and pass: pytest for backend, and for frontend `npm run build` passes and the page was reviewed against its wireframe. It matches the SRS and the wireframe. No secrets committed. A short note in the worklog. And nobody else's work is broken.

**Maneeha:** What about passwords in logs?

**Abdul Rehman Javaid:** Under "no secrets", never print passwords. I'll add that to the list on the board.

**Qurat ul Ain:** And as PO, the five acceptance criteria are the final check. Wrong-password text must match the wireframe exactly. Expired or used links show their own screen.

**Javeria:** Fine. DoD agreed from my side.

**Maneeha:** Agreed.

**Abdul Rehman Javaid:** Agreed. Daily scrum: every day at 10:00, fifteen minutes, standing even on Zoom. Three questions: what did I do yesterday, what will I do today, anything blocking me. Replies to each other's blockers go in the standup file.

**Javeria:** Fifteen minutes strictly? Maneeha talks a lot.

**Maneeha:** Excuse me, I am thorough.

**Abdul Rehman Javaid:** Strictly fifteen. If it needs more, we take it after, only the people involved. Okay, any last questions? No? Then we start. Let's go, inshallah we demo something real on Friday.

**Qurat ul Ain:** Bismillah. See you all at 10:00 tomorrow.

---

## Decisions and action items

**Decisions**
- Sprint goal agreed as written above.
- "Signup" means invitation-based activation (FR-1.3, UC-1); no self-registration. Confirmed by the Product Owner.
- SQLite in dev (`app/backend/tutomax.db`), written portably so it can move to PostgreSQL.
- PyJWT in an HttpOnly cookie plus argon2-cffi; no server-side session table.
- Final estimates: S1-01 3, S1-02 5, S1-03 8, S1-04 2, S1-05 5, S1-06 5, S1-07 5, S1-08 3, S1-09 5, S1-10 5, S1-11 8, S1-12 5, S1-13 8, S1-14 8, S1-15 5. Total 80 points.
- Definition of Done as in PROTOCOL, with "never print passwords" restated.
- Daily scrum at 10:00, 15 minutes, three questions.

**Action items**
- Abdul Rehman Javaid: publish the API contract draft (`docs/api-contract.md`) on Day 1; push S1-02 models as early as possible.
- Javeria: commit sample JSON responses for invite, OTP and reset so Maneeha can mock; build the email outbox early.
- Maneeha: shell first (S1-09), then pages against mocks; push her pages before Wednesday 12 Nov.
- Qurat ul Ain: start seed script against the schema once S1-02 lands; keep time free on Thursday for acceptance.
- All: watch the reduced days (Qurat ul Ain Wed 5, Javeria Fri 7, Abdul Rehman Javaid Tue 11, Maneeha Wed 12) and the code freeze on Thursday 13 Nov.
