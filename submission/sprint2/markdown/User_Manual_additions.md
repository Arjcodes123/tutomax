# Tutomax User Manual: Sprint 2 additions (tutor sign-up, CR-01)

Version: draft, Sprint 2 Day 3 (Mon 30 Nov 2026). Requirements: SRS v1.1, FR-1.3 and FR-1.8 to FR-1.12.
These pages add to the Sprint 1 User Manual. The submitted Sprint 1 manual is not changed.

## Read this first: what is built today

| Status | Meaning |
|---|---|
| **Works** | Built, run by a second person and accepted by the Product Owner |
| **In progress** | Being built, or built and not yet accepted: no second person has run it. Screen texts may still change |
| **Not built** | You cannot do this in the app yet. The text describes what is planned |

| Part | Status |
|---|---|
| Sign-up page and the "Teacher? Sign up with your academy code" link | Works |
| Sign-up service behind the page, and the one-time code after sign-up | Works |
| Waiting for approval page | Works |
| LinkedIn profile field on Accept invitation | Works |
| Academy Admin menu and dashboard counts | Works |
| Suspending an academy | Works |
| Academy Admin: class list, add, edit and deactivate a class | In progress |
| Academy Admin: weekly schedule and tutor subjects screens | **Not built** |
| Academy Admin: enrollment and the remaining menu pages | **Not built** (no screens yet) |
| Academy Admin: join requests, approve, reject | In progress |
| Academy Admin: seeing and regenerating the academy code | In progress |
| Decision emails (approved or rejected) | In progress |

**Join requests are being built and are not accepted yet. Their screen texts below may still change.**

Section numbers below follow the Sprint 1 manual.

---

## 2.1 Accounts are invitation-only (rewritten)

*This replaces Sprint 1 section 2.1. New title: "How you get an account".*

| You are | How you get an account |
|---|---|
| Tutor | By an invitation from your Academy Admin, **or** by signing up with your academy's code (section 2.5) and being approved |
| Parent or Student | By invitation only |
| Academy Admin | By invitation only. The first Academy Admin of a new academy is invited by the Tutomax platform team |
| Platform Admin | Set up by the Tutomax technical team. There is no form |

There is no sign-up for parents, students or administrators.

The sign-in page no longer says "No self sign-up". It has the link **Teacher? Sign up with your academy code**.

An invitation carries your name, email address and role, and you receive an email with a link (sections 2.2 and 2.3).

**LinkedIn profile for invited tutors.** If you are invited as a tutor, the **Accept your invitation** screen also asks for **LinkedIn profile**. It is required (rules in section 2.5). Parents, students and Academy Admins do not see this field. Tutors who already had an account before this change keep working and are not asked for it.

**Sending invitations:** the first Academy Admin's invitation is sent by the Tutomax platform team when it sets up the academy, and can be sent again from the platform pages. The Academy Admin's own screen for inviting tutors, parents and students is **Not built**: until then the technical team creates those invitations.

---

## 2.5 Signing up as a tutor (new)

### What you need

- The **academy code** from the academy you want to teach for: 8 characters. Capital or small letters both work.
- An email address you can open.
- The address of your own **LinkedIn profile**.

### Steps

1. On the sign-in page click **Teacher? Sign up with your academy code**. The page **Sign up as a tutor** opens.
2. Fill in all six fields. There is no role field: an account made here is always a Tutor account.

| Field | What to enter |
|---|---|
| Full name | Your name |
| Email | Your email address |
| Password | At least 8 characters, with a letter and a number (at most 128) |
| Confirm password | The same password again |
| LinkedIn profile | For example `linkedin.com/in/your-name` |
| Academy code | The code from your academy |

3. Click **Sign Up**.
4. The screen **Verify your email** opens with this message: *Your application will be accepted or rejected based on the academy's approval.*
5. Type the 6-digit code from your email and click **Verify**. The code rules of section 2.4 apply (valid 10 minutes, **Resend code**).
6. You see **Waiting for approval** (section 2.6).

[Screenshot to add: Sign up as a tutor]

### Which LinkedIn addresses are accepted

Use the address of a **personal profile**: it contains `linkedin.com/in/` followed by your profile name. You may leave out `https://` and `www.`, and a two-letter country form such as `pk.` is fine.

Not accepted: company or school pages, addresses of other websites, addresses starting with `http://`, and addresses with anything after the profile name (such as `?` and extra text copied from a share button; one `/` at the end is fine). Delete the extra part and try again. Tutomax checks only how the address is written. It never opens the page.

### Messages on this screen

| Message | What to do |
|---|---|
| Name is required. | Enter your name |
| Enter a valid email address. | Correct the email |
| Must be at least 8 characters. / Use at least one letter and one number. | Choose a stronger password |
| Must be at most 128 characters. | Choose a shorter password |
| Confirm your password. / Passwords do not match. | Type the same password in both boxes |
| Enter your LinkedIn profile address, for example linkedin.com/in/your-name. | Use a profile address as described above |
| Enter your academy code. | Type the code |
| That academy code is not valid. Please check the code with your academy. | Check each character, or ask the academy for its current code. No account was created |
| Too many sign-up attempts. Try again in ... | At most 10 attempts per hour from one network, mistakes in the code included. Wait the time shown |

### Good to know

- **No code arrives.** Check junk mail, then use **Resend code**. If this email address already has a Tutomax account, the screen looks the same as a new sign-up and no second account is made. The address receives the email "You already have a Tutomax account" instead: sign in, or use **Forgot password?**. (If you were invited and never entered your code, **Resend code** sends you one.)
- **You closed the page before entering the code.** An unfinished sign-up cannot sign in: the sign-in page says "Incorrect email or password. Please try again." **Do not use Forgot password? for this:** it reports "Password updated", but you still cannot sign in. Fill in the sign-up form again. The newer sign-up replaces the unfinished one and you receive a new code; only the newest code works. At most 5 codes are sent to one address in an hour: after that, older codes stop working and no new one is sent until later.
- **In this test version no real email is sent** (see the Sprint 1 manual, section 9).

---

## 2.6 Waiting for approval (new)

After the code step, and every time you sign in before a decision, you see **Waiting for approval**:

> Your application will be accepted or rejected based on the academy's approval.

> We will email the decision to (your email). Until then the tutor pages are not available.

| Button | What it does |
|---|---|
| **Check again** | Asks whether a decision has been made. If not: "Still waiting. No decision has been made yet." If approved, your tutor pages open |
| **Sign out** | Signs you out. You can sign in again later |

While you wait:

- You cannot open My Schedule, attendance or any other academy page.
- Neither the screen nor the emails about your sign-up name the academy. This is deliberate: nothing about an academy is shown before it accepts you.
- **Forgot password?** works as usual (once you have entered the email code).
- You cannot sign up a second time with the same email, also not for another academy. If you used the wrong code, ask that academy to reject the request.

### After the decision (In progress)

Planned behaviour:

| Decision | What happens |
|---|---|
| Approved | You get the email "You can now sign in". Your account is active. **My Schedule** is empty until the academy gives you classes |
| Rejected | You get a short email that does not name the academy. The waiting account is deleted, so you can no longer sign in with it, and the same email address can sign up again |

---

## If your academy is suspended (new; Works)

The Tutomax platform team can suspend an academy. While it is suspended, nobody of that academy can sign in, enter an email code or accept an invitation: they see "Your academy's access to Tutomax is suspended. Contact your academy." Someone who is already signed in is returned to the sign-in page at their next action. Nothing is deleted, and access returns when the academy is reactivated. The academy's code does not work for new tutor sign-ups during that time. A tutor who is still waiting for approval keeps seeing the waiting page.

---

## Academy Admin guide

### The admin menu and dashboard (Works)

After signing in, an Academy Admin sees the menu **Dashboard, Classes, Enrollment, Fee Structures & Invoices, Reports, Notifications, Join Requests, Users & Invitations**. On a wide screen it is on the left; on a phone it is above the page.

The **Dashboard** greets you by academy name and shows, for your own academy only:

| Figure | Meaning |
|---|---|
| Active Classes | Classes that are not deactivated |
| Enrolled Students | Students enrolled today in at least one active class, each counted once |
| Tutor join requests waiting | Tutors who signed up with your code, entered the email code and are waiting |

**Revenue (MTD)** and **Overdue Invoices** show a dash: billing is not built. A new academy, or one with no active class, sees **Welcome to Tutomax** with the button **+ Create Your First Class**. If the figures cannot be loaded, a message and **Try again** appear. **Enrollment, Fee Structures & Invoices, Reports, Notifications** and **Users & Invitations** open a page marked **Not built yet**.

### Classes (In progress)

Open **Classes** to see every class of your academy, by name, with its subject, code, room, tutor, weekly schedule, the number of students enrolled today and **Active** or **Inactive**.

**Adding a class**

1. Click **+ Add Class**.
2. Enter **Class Name**, **Subject**, **Class Code** (each code once in your academy, capitals do not matter), **Room** (optional), **Start Date**, **End Date** (optional) and **Assign Tutor**. Only tutors with an active, approved account are offered; without one the page tells you so.
3. Click **Save Class**.

**Editing:** click **Edit** on the class, change what you need and click **Save Class**. The dates cannot be moved past an enrollment or a session that already took place. If the class has a weekly schedule, future sessions follow the new dates.

**Deactivating:** click **Deactivate**, read the question and click **Deactivate Class**. Students stay enrolled and history is kept, but no new sessions are scheduled, and the class disappears from the tutor's schedule. A deactivated class cannot be edited or activated again.

The screens for the **weekly schedule** and for **tutor subjects** are **Not built**, so a new class shows "No weekly schedule yet".

### Join requests (In progress)

Planned behaviour of the screen **Join Requests**.

**Your academy code**

- The page will show your academy's code. Give it only to tutors you want to hear from.
- **Regenerate** will make a new code. The old one stops working at once. Requests already waiting stay in the list.
- Every academy already receives a code when it is set up. Today only the platform team's page for the academy shows it, so ask them for it.

**Handling a request**

1. Open **Join Requests**. Waiting tutors are listed, oldest first, with name, email, LinkedIn profile and request date. A tutor appears only after entering the email code. You see requests for your own academy only.
2. Open the **LinkedIn profile** link (it opens in a new tab) and check that the person is who you expect. Tutomax does not check the profile for you.
3. Click **Approve** to activate the account and email the tutor, or **Reject** to delete the waiting account and send a neutral email.

A rejection cannot be undone; the person has to sign up again. After approval you can give the tutor a class on the **Classes** page.

---

## Changes still needed elsewhere in the manual (for the Sprint 2 submission)

To be merged when the features are accepted: the "What you need" line "the email address your academy invited" (1.3), the role landing table (3.1), the placeholder section for Academy Admins (6), the FAQ answer "Can I sign up by myself?" (7.2), and new glossary words: academy code, join request, pending.
