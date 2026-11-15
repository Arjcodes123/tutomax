# Tutomax User Manual (Sprint 1)

Version: Sprint 1 release (final day, 14 Nov 2026)
Audience: tutors, academy administrators, parents and students (no technical knowledge needed)

This manual describes only what Tutomax can do in Sprint 1. Where a part of the system is not built yet, the manual says so. Screen names, button labels and messages are written exactly as the app shows them.

---

## 1. Introduction

### 1.1 What Tutomax is

Tutomax is a web application for tutoring academies. In the long run it will help an academy manage classes, enrolment, fees, reports and notifications. **In Sprint 1 only a small first part exists:**

- Signing in and out, safely.
- Joining by invitation (setting a password and checking your email with a one-time code).
- Resetting a forgotten password.
- A **tutor** area: weekly schedule, session roster and taking attendance.

Everything else (admin tools, parent and student pages, fees, grades, reports) is planned for later and is not available yet. See section 6.

### 1.2 Who it is for and the roles

Every person has exactly one role. The role decides what you see after you sign in.

| Role (as shown in the app) | Who this is | What you can do in Sprint 1 |
|---|---|---|
| Tutor | A teacher at an academy | Use the full tutor area (section 5) |
| Academy Admin | The person who runs an academy | Sign in. You then see a "Coming in Sprint 2" page |
| Parent | A parent or guardian of a student | Sign in. You then see a "Coming in Sprint 2" page |
| Student | A learner | Sign in. You then see a "Coming in Sprint 2" page |
| Platform Admin | Staff of the Tutomax platform itself | Sign in. You then see a "Coming in Sprint 2" page |

### 1.3 What you need

- A computer, tablet or phone with an up-to-date web browser.
- The email address your academy invited.
- Access to that email inbox.

---

## 2. Getting started: your account

### 2.1 Accounts are invitation-only

You cannot create an account yourself. There is no "Sign up" or "Register" button, on purpose. The sign-in page says:

> No self sign-up: accounts are created only by an Academy Admin invitation or by the platform team.

An Academy Admin invites you with your name, email address and role (tutor, parent or student). You then receive an email with a link.

**Important for this release:** the screen an administrator would use to send invitations is not built yet (it comes in Sprint 2). In Sprint 1 the invitation is created by the technical team, behind the scenes. If you are an academy admin and want to invite someone now, ask the person who installed Tutomax (see section 9).

### 2.2 Accepting your invitation

The invitation link is valid for **7 days** and can be used **once**.

1. Open the email and click the link. It opens the screen **Accept your invitation**.
2. Check the text at the top. It reads "You're invited" and tells you who invited you, the academy and your role.
3. The field **Full Name (from invitation)** is filled in for you and cannot be changed.
4. In **Create Password**, type a password. The rule shown under the box is: *At least 8 characters, with a letter and a number.* (A password can be at most 128 characters.)
5. In **Confirm Password**, type the same password again.
6. Click **Activate Account**.

[Screenshot: Accept Invitation - Set Password]

If something is wrong with the passwords, the screen shows one of these messages next to the box:

| Message | What it means |
|---|---|
| Must be at least 8 characters. | The password is too short |
| Use at least one letter and one number. | Add a letter or a digit |
| Confirm your password. | The second box is empty |
| Passwords do not match. | The two boxes are different |

### 2.3 If your invitation link does not work

If the link is too old, was already used, or is incomplete, you see the screen **This invitation isn't valid** with the message:

> This link has expired or was already used.

and the line "Please ask your Academy Admin to send you a new invitation." Click **Back to Login** and contact your academy. A new invitation replaces the older one, and the older link stops working.

[Screenshot: Invitation Link Expired]

### 2.4 Verifying your email with a one-time code (OTP)

After **Activate Account** you land on the screen **Verify your email**. A green message says "Account activated. We emailed you a 6-digit code."

1. Open the new email and find the 6-digit code.
2. Type it into **Verification code** (digits only, 6 of them).
3. Click **Verify**.
4. If the code is right, you are signed in and taken to your home page. A tutor lands on **My Schedule**.

[Screenshot: Verify your email]

Rules about the code:

| Rule | Detail |
|---|---|
| Length | 6 digits |
| Valid for | 10 minutes |
| Wrong guesses | 5 wrong tries lock that code. You must request a new one |
| New code | Click **Resend code**. A new code cancels the earlier one |
| Waiting time | After you ask for a code you must wait 60 seconds. The button then reads "Resend code in 60s" and counts down |
| Limit per hour | At most 5 codes per hour for one account |

Messages you may see on this screen:

| Message | What to do |
|---|---|
| Enter the 6-digit code from your email. | The box is not exactly 6 digits. Fix it and click **Verify** |
| That code is not correct or has expired. 4 attempts left. You can request a new code below. | Check the code, or click **Resend code**. The number of attempts left goes down each time |
| Too many wrong attempts. Request a new code. | The code is locked. Click **Resend code** (wait for the countdown) |
| If this email is waiting for verification, a new code is on its way. It can take a minute. | Wait one minute, then check your inbox and junk folder |
| Too many requests from this device. Please try again later. Try again in about N minutes. | You or others on your network asked too often. Wait the time shown |

Note on "attempts left": the app never tells you whether an email address has an account. For safety, an expired code and a wrong code look the same.

If you close the window before finishing, simply go to the sign-in page and sign in with the new password. The app sends you back to **Verify your email** until the code step is done (see 3.4).

---

## 3. Signing in and out

### 3.1 Signing in

1. Open the Tutomax address given to you by your academy. The page **Sign in to continue** opens.
2. Type your email in **Email** (the box shows "you@academy.com" as a hint).
3. Type your password in **Password**.
4. Click **Sign In**.

[Screenshot: Login]

You are taken to the page for your role:

| Role | You land on |
|---|---|
| Tutor | **My Schedule** (the tutor dashboard) |
| Academy Admin | A "Coming in Sprint 2" page called **Academy dashboard** |
| Parent or Student | A "Coming in Sprint 2" page called **Home** |
| Platform Admin | A "Coming in Sprint 2" page called **Academies** |

If you were working on a page and your session ended earlier, the app returns you to that page after you sign in.

Under the form, the page lists the roles: Academy Admin, Tutor, Parent / Student, Platform Admin. This is only information.

### 3.2 Wrong password or unknown email

If the email or password is wrong, a red message appears and the password box is cleared:

> Incorrect email or password. Please try again.

The same message is shown if the email does not exist. This is deliberate, so that nobody can find out who has an account.

[Screenshot: Login - Invalid Credentials]

Other messages on this screen:

| Message | Meaning and what to do |
|---|---|
| Enter your email. | The Email box is empty |
| Enter your password. | The Password box is empty |
| Too many attempts. Try again in 15 minutes. | 5 wrong passwords for the same email within 15 minutes lock sign-in for 15 minutes. Wait, or use **Forgot password?** |
| This account has been deactivated. Contact your academy. | Your account was switched off. Contact your academy |
| Could not reach the server. Check your connection and try again. | Check your internet connection and try again |
| Your password was changed. Please sign in again. | A blue note shown after your password was changed (for example on another device). Sign in with the new password |

If your password is correct but you never finished the code step, you are sent to **Verify your email** instead. Enter the code (or click **Resend code**).

### 3.3 Signing out

Every signed-in page has a top bar with the word **TUTOMAX**, your name and role (on wide screens, for example "Sana Rahim (Tutor)"), and a **Sign out** button.

1. Click **Sign out**.
2. You return to the sign-in page.

If sign-out fails (for example, your connection dropped), a red message appears: "Could not sign out. Check your connection and try again." You are still signed in. Try again.

Tip: always sign out on a shared computer.

### 3.4 Session timeout

For your safety, Tutomax signs you out after **30 minutes without activity**. Each click on a page that loads data counts as activity. There is also a hard limit of 12 hours after you sign in.

When this happens, the screen **Your session has expired** appears with the text "For your security, you were signed out after a period of inactivity." Type your email and password and click **Sign In Again**. You return to the page you were on.

[Screenshot: Session Timeout - Re-authenticate]

Anything you typed but did not save (for example attendance marks not yet submitted) may be lost, so submit attendance before leaving a page idle.

### 3.5 Access denied

If you open a page that your role is not allowed to use, you see **Access denied** with the text "You don't have permission to view this page." Click **Back to My Dashboard** (when signed in) or **Back to Login** (when not).

Examples: a tutor opening an admin address, or opening another tutor's session page.

[Screenshot: Access Denied]

Other pages you may meet:

| Page | When |
|---|---|
| **Page not found** (link "Go home") | The address does not exist |

---

## 4. Forgot or reset your password

Forgetting a password is a two-step process.

### 4.1 Step 1 of 2: ask for a reset link

1. On the sign-in page click **Forgot password?**.
2. On **Reset your password** (Step 1 of 2) type your email in **Account Email**.
3. Click **Send Reset Link**.
4. A green box says **Reset link emailed**: "If an account exists for your-email, a link is on its way. It works for 24 hours."

[Screenshot: Forgot Password - Request Reset]

The message is the same whether or not the email has an account. This protects everyone's privacy. If nothing arrives within a few minutes, check the junk folder and make sure you typed the right address.

| Message | What to do |
|---|---|
| Enter a valid email address. | Fix the address (it needs an @ and a dot) |
| Too many requests. Try again in 60 minutes. | You asked too often from this device. Wait the time shown |
| Could not reach the server. Check your connection and try again. | Check your connection |

Limits: the link works for 24 hours and once only. A new request cancels older links. Only 3 links per hour are sent for one account.

### 4.2 Step 2 of 2: choose a new password

1. Click the link in the email. The page **Set a new password** (Step 2 of 2) opens.
2. Type a new password in **New Password** (at least 8 characters, with a letter and a number).
3. Type it again in **Confirm New Password**.
4. Click **Update Password**.
5. The page shows **Password updated**: "You can now sign in with your new password." Click **Go to Login**.

[Screenshot: Reset Password - Set New Password]

If the password is too weak or the two boxes differ, you see the same messages as in 2.2 and the link is not used up, so you can correct it and try again.

### 4.3 When the reset link is no longer valid

The page **This reset link isn't valid** appears with: "This link has expired or was already used. Reset links expire after 24 hours." Click **Request a new link** to start again.

### 4.4 After a reset

All older sessions of your account (for example on another device) are signed out. If you are still signed in elsewhere, you will be asked to sign in again with the new password.

---

## 5. Tutor guide

This section is for users with the **Tutor** role. After signing in you see the **teacher menu** at the top:

| Menu item | What it does |
|---|---|
| My Schedule | Your dashboard and weekly schedule |
| Attendance | A list of this week's sessions up to today, to mark attendance |
| Grades (soon) | Greyed out. Grades are not built yet and cannot be clicked |

### 5.1 My Schedule: dashboard tiles

The page **My Schedule** opens with "Hello, <your name>." and four tiles:

| Tile | Meaning |
|---|---|
| Sessions today | Number of sessions you teach today |
| Sessions this week | Number of sessions you teach this week (Monday to Sunday) |
| Active classes | Classes of yours that are currently active |
| Active students | Students currently enrolled in your active classes |

Cancelled sessions are not counted in the first two tiles. Below the tiles a line reads "Next session:" followed by a link (class name), day, date, time and room. If there is none it says "No upcoming sessions."

[Screenshot: My Schedule - Weekly View]

### 5.2 The weekly schedule

Below the tiles, the heading shows **This Week** and the dates (for example "9 Nov to 15 Nov"). Sessions are shown as cards.

- Wide screens: a grid with one column per day. Monday to Friday are always shown. Saturday and Sunday appear only if you have a session. A day without sessions says "No sessions".
- Each card shows the class name, a small number (how many students are enrolled), the start and end time (for example "9:00 AM to 10:00 AM") and the room.
- Today's day heading is highlighted.

Buttons above the grid:

| Button | What it does |
|---|---|
| Previous week | Shows the week before the one on screen |
| This week | Jumps back to the current week (greyed out when you are already there) |
| Next week | Shows the following week |

If the week is empty the page says "No sessions this week."

If the page cannot load you see a red message and a **Try again** button.

### 5.3 Session detail and roster

Click any session card. The session page opens. Its title shows the class and date, for example "Math 101 - Thu, Nov 12, 2026, 9:00 AM", and underneath the subject, time range and room.

The roster table has two columns, **Student** and **Enrollment Status**:

| Enrollment Status | Meaning |
|---|---|
| Active | The student is enrolled on the day of this session |
| Ended | The student left the class before this session |
| Upcoming | The student joins the class after this session |

The status is worked out for the date of that session, not for today. Only students with status **Active** are asked for attendance.

If no one is enrolled the page says "No students are enrolled in this class."

Use **Back to My Schedule** (top left) to return.

[Screenshot: My Schedule - Session Detail / Roster]

### 5.4 Taking attendance

You can start from the session page (**Take Attendance** button) or from the menu item **Attendance**, which lists this week's sessions up to today, newest first, each with a **Take Attendance** button. Today's sessions are listed from the start of the day, even if the class is later in the day.

1. Open the attendance sheet. The title is the class name, with the line "Session:" and the date and time.
2. The sheet lists each active student, alphabetically. **Everyone starts as Present.**
3. For each student choose **Present** or **Absent**.
4. A counter above the table updates, for example "18 present, 2 absent". The button **Mark all present** resets everyone to Present.
5. Click **Submit Attendance**.

[Screenshot: Attendance Entry - Mark Present/Absent]

Every active student must be marked. If the app says "Please mark every student before submitting." check that no student is missing.

### 5.5 The confirmation screen

After a successful submit you see **Attendance Saved**, with "Saved to term history", the counts **Present** and **Absent**, and the class, date and time.

| Button | What it does |
|---|---|
| Back to Schedule | Returns to My Schedule |
| Correct marks | Returns to the sheet so you can change marks |

[Screenshot: Attendance Entry - Submitted Confirmation]

### 5.6 Correcting marks

You can fix a mistake at any time after submitting.

1. On the confirmation screen click **Correct marks**, or open the session again later.
2. A blue note says "Attendance was already submitted for this session. You can correct the marks and submit again."
3. Change the marks and click **Submit Attendance** again.

Every first mark and every later change is kept in a history (who changed what, and when). Submitting without changing anything adds nothing to the history. In this release the history is stored but there is no screen to view it.

If two people (or two browser tabs) correct the same mark at once, the last one saved wins.

### 5.7 Future, cancelled and inactive sessions

| Situation | What you see |
|---|---|
| Session is in the future | Note: "This session has not happened yet (date), so attendance cannot be taken until that day." The buttons are greyed out |
| Session was cancelled | The schedule card shows the class name crossed out and "Cancelled". The session page says "This session was cancelled." and "Attendance cannot be taken for this session." The attendance page says "This session was cancelled, so attendance cannot be taken." |
| Class is no longer active | "This class is no longer active." Attendance cannot be taken |
| No student enrolled on that date | "No students are enrolled on the date of this session, so there is nothing to mark." |

A session can be marked from the start of the day it takes place (only the date is compared, not the time).

### 5.8 Sessions that are not yours

Tutors can only see and mark classes assigned to them.

- Opening the attendance page of a class taught by another tutor in your academy shows the page **Attendance** with the red message "You're not assigned to this class." and the link **Back to My Schedule**.
- Opening the session page of such a class takes you to **Access denied** (see 3.5).
- A session that does not exist, or that belongs to another academy, shows "This session does not exist or is not available to you."

[Screenshot: Attendance Entry - Access Denied]

### 5.9 Using Tutomax on a phone

On a narrow screen (a phone) the weekly grid becomes a **list**: one block per day that has sessions, with the full day name, date, and each session as a card that also shows the subject. All the buttons work the same way. The sheets for attendance and roster use the full width.

[Screenshot: My Schedule - Mobile / Responsive View]

Honest note: the phone view has so far only been checked in a desktop browser at phone width, not on a real phone.

### 5.10 Attendance errors

| Message | What it means and what to do |
|---|---|
| Please mark every student before submitting. | Someone is unmarked. Mark them and submit again |
| This session has not happened yet. | You tried to submit before the day. Wait until the session day |
| Some students are not in this session's roster. | The class list changed. Reload the page and try again |
| Attendance was changed at the same time. Please reload and try again. | Another person saved at the same moment. Reload and check the marks |
| Could not load attendance. | Click **Try again** or check your connection |
| Something went wrong. Please try again. | Try again. If it keeps happening, tell your academy |

---

## 6. What other roles see in this release

Honest summary: **Sprint 1 only delivers the tutor area.** The other four roles can sign in (their invitation, one-time code, password reset and sign-out all work), but after signing in they see a placeholder page and nothing else.

The placeholder shows the title for the role, a badge **Coming in Sprint 2**, and a message such as:

> Welcome, <your name>. You are signed in as <role> at <academy>. This part of Tutomax is not built yet. Your sign in works, and you can sign out with the button at the top.

Above it is a menu. Only the first item is a real link and it leads back to the same page. The other items are greyed out and marked "(soon)".

| Role | Page title | Menu items (all but the first are greyed out) |
|---|---|---|
| Academy Admin | Academy dashboard | Dashboard, Classes, Enrollment, Fee Structures & Invoices, Reports, Notifications |
| Parent | Home | Home, Fees, Alerts |
| Student | Home | Home, Fees, Alerts |
| Platform Admin | Academies | Academies, Users, System Health, Audit Trail |

What this means for you:

- **Academy Admins** cannot yet manage classes, enrolment, fees, reports or send invitations from the app.
- **Parents and Students** cannot yet see attendance, fees or alerts.
- **Platform Admins** cannot yet manage academies or users.
- These pages will arrive in a later release (planned for Sprint 2). Do not expect them now.

[Screenshot: Coming in Sprint 2 placeholder]

---

## 7. Troubleshooting and FAQ

### 7.1 Messages and what to do

| What you see | What to do |
|---|---|
| Incorrect email or password. Please try again. | Check spelling and caps lock. Use **Forgot password?** if needed |
| Too many attempts. Try again in 15 minutes. | Wait 15 minutes, or reset your password |
| Please verify your email to continue. (you are sent to Verify your email) | Enter the 6-digit code from your email, or **Resend code** |
| That code is not correct or has expired. | Re-type the code or click **Resend code** |
| Too many wrong attempts. Request a new code. | Click **Resend code** and use the newest email |
| Resend code in 60s | Wait for the countdown to finish |
| Too many requests from this device. Please try again later. | Wait the time shown, then try again |
| This link has expired or was already used. | Ask for a new invitation (invites) or use **Request a new link** (password reset) |
| This account has been deactivated. Contact your academy. | Contact your academy |
| Your session has expired | Use **Sign In Again** |
| Your password was changed. Please sign in again. | Sign in with your new password |
| You don't have permission to view this page. | Use **Back to My Dashboard**. Ask your academy if you think you should have access |
| You're not assigned to this class. | You can only mark attendance for your own classes |
| This session does not exist or is not available to you. | Return to **My Schedule** and open the session from there |
| This session has not happened yet. | Attendance opens on the day of the session |
| Could not reach the server. Check your connection and try again. | Check your internet, then try again |
| Something went wrong on our side. Please try again in a moment. | Wait a minute and try again |
| Coming in Sprint 2 | Not an error: your role's pages are not built yet |

### 7.2 Frequently asked questions

**Can I sign up by myself?** No. Accounts come only from an invitation.

**I did not receive an email.** Wait a minute, then check junk or spam. Verify that the academy used the right address. In this Sprint 1 test version the emails are not delivered to real inboxes; see section 9.

**My invitation link says it expired.** Links last 7 days and work once. Ask your admin for a new invitation (this cancels the old one).

**How long is the one-time code valid?** 10 minutes. Request a new one with **Resend code**.

**What makes a good password?** At least 8 characters, with at least one letter and one number. Longer is better.

**Why was I signed out?** Either 30 minutes without activity, or your password was changed. The sign-in page tells you which.

**I changed my password. Am I signed out on my phone?** Yes. Every other device must sign in again.

**I marked the wrong student absent.** Open the session again, click **Correct marks** (or open the sheet), change the mark and click **Submit Attendance**.

**Can I mark attendance for next week?** No. Only on or after the day of the session.

**A student is missing from my attendance sheet.** The sheet shows only students whose enrolment is Active on the session date. Check the roster for status Ended or Upcoming.

**Where are Grades?** The menu item is greyed out and marked "(soon)". Grades are not built yet.

**Where do I see attendance as a parent or student?** Not available yet (Sprint 2).

---

## 8. Glossary

| Term | Meaning |
|---|---|
| Academy | A tutoring business that uses Tutomax. All its data is kept separate from other academies |
| Academy Admin | The person who runs an academy and invites people |
| Active (enrollment status) | The student is enrolled on the day of that session |
| Ended (enrollment status) | The student's enrolment finished before that session |
| Upcoming (enrollment status) | The student's enrolment starts after that session |
| Attendance | The record of who was Present or Absent in a session |
| Class | A group of students taught by one tutor on a fixed timetable, such as Math 101 |
| Correct marks | Changing attendance after you submitted it |
| Dashboard | The first page you see after sign-in |
| Enrollment | A student's place in a class, with start and end dates |
| Idle timeout | Automatic sign-out after 30 minutes of no activity |
| Invitation | An email with a one-time link that lets you create your account |
| OTP (one-time password / code) | The 6-digit code sent to your email to prove it is yours |
| Parent / Student | Roles that exist but have only a placeholder page in Sprint 1 |
| Platform Admin | Staff of Tutomax itself, not tied to one academy |
| Roster | The list of students of a class for a session |
| Session | One lesson on one day at a set time, in a room |
| Session (sign-in) | The period while you are signed in. It ends when you sign out or time out |
| Sprint | A short development period. Sprint 1 is this release; Sprint 2 comes next |
| Tutor | A teacher with a schedule and attendance sheets |

---

## 9. Appendix: for the person installing Tutomax

This part is for whoever sets up the demo or test copy. Ordinary users can skip it.

- **Run steps:** follow `README.md` in the project folder. Sections 1 and 1b give the one-command start (`dev.cmd`), then open http://localhost:5173.
- **Demo accounts:** the table in section 4 of the README lists one account per role (tutor, academy admin, parent, student, platform admin). The main tutor demo account is in that table. The demo script is `sprint/reports/demo-checklist.md`.
- **Password for demo accounts:** all demo accounts share one development password. It is not printed in this manual. The README says to look in `app/backend/app/seed.py`, or use the value you set in the environment variable `TUTOMAX_SEED_PASSWORD` before seeding. Never share it outside the test team.
- **Emails in this version:** no real email is sent. The invitation link, the one-time code and the reset link are written to files in `app/backend/outbox/` (README section 2). Open the newest file to copy a link or the code (it is in `meta.otp`).
- **Sending an invitation:** there is no admin screen yet. README section 5 ("Try the main flow") explains how to create one through the API page at http://localhost:8000/docs.
- **Known limits:** README section 8 lists the Sprint 1 limitations (for example, lockout counters reset when the server restarts, and it is a development system, not a production one).
