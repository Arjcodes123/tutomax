# Tutomax User Manual (Sprint 2)

Version: Sprint 2 final (Day 8, round 2). Written by Qurat ul Ain (Product Owner).
Audience: platform administrators, academy administrators, tutors, students and parents. No technical knowledge is needed except in section 12, which is for the person who installs Tutomax.

This manual replaces the Sprint 1 manual (`submission/markdown/7_User_Manual.md`) and describes what Tutomax can do at the end of Sprint 2. Screen names, button labels and messages are written as the app shows them. Where a part is not built, or has not been run by a second person, the manual says so in plain words (see 1.4 and section 13).

---

## 1. Introduction

### 1.1 What Tutomax is

Tutomax is a web application for tutoring academies. An academy uses it to set up classes and tutors, enroll students, take attendance, issue fees and invoices, record grades, read reports and send reminders. Students and parents see attendance, grades and fees on their phone.

### 1.2 Roles

Every person has exactly one role, and one email address belongs to one account in one academy. The role decides what you see after you sign in.

| Role | Who this is | Where you land after sign-in | Section |
|---|---|---|---|
| Platform Admin | Staff of Tutomax itself. Sets up academies | **Academies** (`/platform`) | 5 |
| Academy Admin | The person who runs one academy | **Dashboard** (`/admin/dashboard`) | 6 |
| Tutor | A teacher at an academy | **My Schedule** (`/teacher/dashboard`) | 7 |
| Student | A learner | **Home** (`/home`) | 8 |
| Parent | A parent or guardian of one or more students | **Home** (`/home`), with a child selector | 9 |

### 1.3 What you need

- A computer, tablet or phone with an up-to-date web browser. The pages are built for 360 px wide phones and up to wide laptops.
- An email address you can open, and the invitation or the academy code described in section 2.
- If you are installing the demo yourself: section 12.

### 1.4 What works and what does not (read this first)

"Works" means it was built, run in a browser by someone other than its author and written down. "Built, not yet run by a second person" means the code and its tests pass but nobody else has written a run yet (this was the state of the Day 8 additions when this manual was written). "Not built" means the screen does not exist.

| Part | Status |
|---|---|
| Sign in, sign out, session timeout, forgot and reset password, one-time code | Works (since Sprint 1) |
| Tutor sign-up with an academy code, waiting for approval, approve or reject | Works |
| Platform Admin: onboard academy, academy page, suspend, reactivate | Works |
| Academy Admin: dashboard, invitations, classes, weekly schedule, tutor subjects, enrollment and transfer | Works |
| Academy Admin: fee structures, invoices, payment attempts, reminder email | Works |
| Student and parent: fees and paying an invoice on the **test gateway** | Works |
| Student home (attendance, upcoming classes, amount due, latest grade) | Works |
| Reports: attendance and revenue, with CSV download | Works |
| Notification emails (absence alert, fee reminders) | Works (by a command, section 11) |
| Terms page, tutor grade entry and history, admin grade history, student grades page | **Built; browser walk and second-person run of the pages are listed in the Sprint Backlog (section 13)** |
| Student detail page (screen 21), enrollment filters, leaving the academy | **Built; see the Sprint Backlog for who ran it** |
| Parent home with a child selector | Built; run by the Product Owner against the real API (section 9) |
| Linking a parent to a child, listing and removing links (Users & Invitations) | Built and run by a second person in a real browser at laptop, tablet and phone width (section 6.4) |
| Notifications page (delivery status, retry) and the email preview page | Built; delivery status run by a second person |
| Alerts page for students and parents | Built on Day 8 (section 8.4); see the Sprint Backlog for its run |
| Log out confirmation ("Log out of Tutomax?") | Built on Day 8 (section 3.2) |
| Settings and audit trail (Academy Admin), Platform Admin Users and System Health | Built; run by a second person in a real browser (sections 5.4, 5.5, 6.15) |
| Installing Tutomax as an app (PWA) and the offline notice | Built; checked in a headless browser only, **not on a real phone** (section 4.1) |
| Grade trends report, PDF export, charts in reports, a Platform Admin audit page across all academies | **Not built or cut** (section 13) |
| Real email, PostgreSQL, real card payments | **Not part of this version** (section 11.4) |

---

## 2. How you get an account

There are three ways in. You never register yourself as an administrator, student or parent.

| You are | How you get an account |
|---|---|
| Platform Admin | Created by the technical team with one command (section 12.3). There is no form |
| Academy Admin | Invited by the Platform Admin when the academy is set up |
| Tutor | Invited by your Academy Admin, **or** you sign up yourself with your academy's code (2.2) and the admin approves you |
| Student, Parent | Invited by your Academy Admin only |

### 2.1 Accepting an invitation

The invitation email contains a link. It is valid for **7 days** and works **once**. A new invitation for the same address cancels the older one.

1. Open the link. The screen **Accept your invitation** opens. It names who invited you, the academy and your role.
2. **Full Name (from invitation)** is filled in and cannot be changed.
3. If you are a tutor you also fill in **LinkedIn profile** (for example `linkedin.com/in/your-name`; a personal profile, never a company page; Tutomax checks only how the address is written and never opens it).
4. Type a password in **Create Password** (at least 8 characters, with a letter and a number; at most 128) and again in **Confirm Password**.
5. Click **Activate Account**.
6. The screen **Verify your email** opens. Type the 6-digit code from the second email and click **Verify**. You are signed in and taken to your home page.

If something is wrong the page says so next to the box (for example "Must be at least 8 characters.", "Use at least one letter and one number.", "Passwords do not match."). If the link is old or used, the page **This invitation isn't valid** says "This link has expired or was already used." Click **Back to Login** and ask your academy for a new invitation.

**Rules about the 6-digit code:** valid 10 minutes; 5 wrong tries lock that code (click **Resend code**; a new code cancels the old one); after you ask for a code you wait 60 seconds ("Resend code in 60s"); at most 5 codes per hour. If you close the window early, sign in with your new password and the app returns you to **Verify your email**.

### 2.2 Signing up as a tutor with your academy's code

You need: the **academy code** (8 characters, capital or small letters both work), an email address you can open and your LinkedIn profile address.

1. On the sign-in page click **Teacher? Sign up with your academy code**. The page **Sign up as a tutor** opens.
2. Fill in **Full name, Email, Password, Confirm password, LinkedIn profile, Academy code**. There is no role field: this form always makes a Tutor account.
3. Click **Sign Up**.
4. **Verify your email** opens ("Your application will be accepted or rejected based on the academy's approval."). Type the 6-digit code from the email and click **Verify**.
5. You see **Waiting for approval**. Neither this page nor the emails name the academy; this is deliberate.

| Button on Waiting for approval | What it does |
|---|---|
| **Check again** | Asks whether a decision exists. "Still waiting. No decision has been made yet." or your tutor pages open |
| **Sign out** | Signs you out. Sign in later to check again |

While you wait you cannot open any academy page. The academy decides (section 6.3):

| Decision | What happens to you |
|---|---|
| Approved | You get the email "Your Tutomax application was approved". Sign in; **My Schedule** is empty until the academy gives you a class |
| Rejected | You get a short email "Your Tutomax application" that does not name the academy. The waiting account is deleted; the same address may sign up again |

Messages on the sign-up page: "Name is required.", "Enter a valid email address.", "Must be at least 8 characters.", "Passwords do not match.", "Enter your LinkedIn profile address, for example linkedin.com/in/your-name.", "Enter your academy code.", "That academy code is not valid. Please check the code with your academy." (no account was made), "Too many sign-up attempts. Try again in ..." (at most 10 attempts per hour from one network).

**Good to know:** if the address already has an account, the screen looks the same and no second account is made; the address receives the email "You already have a Tutomax account". If you close the page before entering the code, sign-in says "Incorrect email or password": fill in the sign-up form again (the newer sign-up replaces the unfinished one and sends a new code). **Do not use Forgot password? for that case.**

### 2.3 If your academy is suspended

The Platform Admin can suspend an academy. While it is suspended nobody of that academy can sign in or accept an invitation: "Your academy's access to Tutomax is suspended. Contact your academy." Nothing is deleted. The academy code does not work for new sign-ups during that time.

---

## 3. Signing in and out

### 3.1 Signing in

1. Open the Tutomax address of your academy. **Sign in to continue** opens.
2. Type **Email** and **Password** and click **Sign In**.
3. You land on the page of your role (table in 1.2). If you were working when your session ended, the app returns you to that page after sign-in.

| Message | Meaning and what to do |
|---|---|
| Incorrect email or password. Please try again. | Wrong password or unknown email (the same message on purpose) |
| Too many attempts. Try again in 15 minutes. | 5 wrong passwords for one email in 15 minutes lock sign-in for 15 minutes. Wait, or use **Forgot password?** |
| This account has been deactivated. Contact your academy. | Your account was switched off (for example the academy ended your enrollment) |
| Could not reach the server. Check your connection and try again. | Check the connection |
| Your password was changed. Please sign in again. | Shown after a password change on another device |

### 3.2 Signing out and the session timeout

Click **Sign out** in the top bar (it shows **TUTOMAX**, your name and role). A box asks **Log out of Tutomax?** with **Log Out** and **Cancel**; Cancel (or the Escape key) keeps you signed in, and the box does not close the page behind it. You are signed out automatically after **30 minutes without activity** and after 12 hours in any case. The page **Your session has expired** appears; type your password and click **Sign In Again**. Anything you typed and did not save (for example grades not yet saved) can be lost, so save before you leave a page idle.

### 3.3 Forgot or reset your password

1. On the sign-in page click **Forgot password?**, type your email in **Account Email** and click **Send Reset Link**. The page says **Reset link emailed**; it says the same whether or not the address has an account. The link works for 24 hours and once; at most 3 links per hour.
2. Open the email, click the link, type the new password twice and click **Update Password**. Click **Go to Login**.
3. If the link no longer works, the page **This reset link isn't valid** offers **Request a new link**.

After a reset every older session of your account is signed out.

### 3.4 Access denied and not found

A page your role may not use shows **Access denied** ("You don't have permission to view this page.") with a button back to your home. An address that does not exist shows **Page not found**.

---

## 4. Common screen elements

- **Menu:** on a laptop it is a column on the left (academy admin, Platform Admin) or a row at the top (tutor, student, parent); on a phone it wraps above the page.
- **Try again:** every list shows a red message and a **Try again** button when the server cannot be reached.
- **Dates** are shown as, for example, `15 Oct 2026`. Money is shown as `PKR 5243.08` (the academy's currency, as the server calculated it).
- **Status words** (Paid, Overdue, Active, Ended) are always written; the colour only helps.

### 4.1 Installing Tutomax as an app, and working offline

Tutomax can be installed like an app (a Progressive Web App). It needs a secure address (https, or `localhost` on the same computer).

1. Open Tutomax in Chrome or Edge. When the browser allows it, a button **Install app** appears above the page. Click it and confirm. (On an iPhone use Share, then Add to Home Screen; the icon is a square with the letter T.)
2. Open it from the icon. It runs in its own window without the address bar.
3. If the connection drops, a notice says "You are offline. Pages you already opened may show old data, and nothing can be saved until you are back online." The shell of the app opens; **no private data is stored on the device** and the data pages say they cannot be reached until you are back online.

Checked: the installability test of the browser (no error), the icons, the service worker and the offline shell, in a headless browser. **Not checked: a real phone, the real install prompt, Lighthouse.**

---

## 5. Platform Admin guide

The Platform Admin sets up academies. After sign-in you see **Academies**; the menu also lists **Users** and **System Health** (sections 5.4 and 5.5).

### 5.1 The academy list

**All academies** lists every academy with its name and admin, its status (Active or Suspended) and its user count. Click an academy to open its page.

### 5.2 Onboarding a new academy

1. Click **+ Onboard Academy**. **Onboard New Academy** opens.
2. Fill in **Academy Name**, **Currency** (three letters, for example PKR), **Tax Rate** (percent, 0 to 100, at most 2 decimals), **First Academy Admin - Name** and **First Academy Admin - Email**.
3. Click the onboard button. The confirmation shows the **academy code** (8 characters). Note it: tutors need it to sign up (2.2). **What happens next** explains that the first admin receives an invitation email.

### 5.3 The academy page

It shows the academy code, currency, tax rate, the first admin, counts of **Classes, Students, Tutors** and **All accounts**. You can:

- send the first admin's invitation **again** (type **Admin name** and **Admin email**) until that admin has accepted;
- **Suspend** the academy: its users cannot sign in and its code does not work. **Reactivate** restores access. Nothing is deleted. Suspending and reactivating are written to the audit trail of that academy (6.15).

### 5.4 Users (all academies)

**Users** lists every account of every academy: name, email, role, academy and state (active, deactivated, waiting for approval). Use **Name or email**, **Role**, **State** and **Academy number** (the number in the address of an academy page) and click **Search**. The list is paged. It never shows a password, a code or a token. Only the Platform Admin can open this page; an Academy Admin who types the address is refused (Access denied).

### 5.5 System Health

**System Health** shows one line per check with a word (ok, warning, attention): the database, whether the database structure is at the version the program expects, the secret key, demo mode, the secure cookie, email and payments, and numbers: academies, users, failed emails, locked addresses and unpaid invoices. In the demo it says **attention** because the demo uses the public development key and the test gateway; this is correct and is what the owner changes before a real launch (section 12.2). No secret value is ever shown.


---

## 6. Academy Admin guide

The menu: **Dashboard, Classes, Enrollment, Terms, Grade History, Fee Structures & Invoices, Reports, Notifications, Join Requests, Users & Invitations.** Everything you see belongs to your own academy only.

### 6.1 The dashboard

| Figure | Meaning |
|---|---|
| Active Classes | Classes that are not deactivated |
| Enrolled Students | Students enrolled today in at least one active class, each counted once |
| Tutor join requests waiting | Tutors who signed up with your code and verified their email |
| Revenue (MTD) | Total of invoices paid since the 1st of this month, tax included, in your currency |
| Overdue Invoices | Unpaid invoices past their due date |

A new academy sees **Welcome to Tutomax** with **+ Create Your First Class**.

### 6.2 Your academy code

Open **Join Requests**. At the top the **Academy code** is shown. Give it only to tutors you want to hear from. **Regenerate...** asks "Replace the academy code?"; **Replace code** makes a new code and the old one stops working at once (requests already made stay), **Keep this code** cancels.

### 6.3 Approving or rejecting tutors

Waiting tutors are listed oldest first with name, email, **LinkedIn profile** (opens in a new tab: check that the person is who you expect; Tutomax does not check it for you) and request date. A tutor appears only after entering the email code.

- **Approve** activates the account and emails the tutor. Then give the tutor a class (6.5).
- **Reject...** asks you to confirm with **Reject request** ("The pending account is deleted and they get an email. They can sign up again."). It cannot be undone.

### 6.4 Inviting tutors, students and parents

Open **Users & Invitations**.

1. Under **Invite someone** type **Full Name** and **Email** and choose the role (tutor, student or parent).
2. For a student you may choose **Add to a class (optional)**; the student is enrolled when they accept, from that day (or from the class start date). "No class yet" enrolls later.
3. Click **Send Invitation**. A green message says the invitation was sent; if the email could not be sent the page says so and you can resend.

Below the form the list shows every invitation not yet accepted, with its state in words (open or expired) and a **Resend** button. Resending cancels the older link. When everyone accepted, the list says "No invitation is waiting. Everyone you invited has accepted."

An address that already has an account cannot be invited again. A parent linked to a child at invitation time sees that child.

**Linking a parent who already has an account to a child.** Further down the same page, the block **Link a parent to a child (N linked)** has two lists:

1. Choose the **Parent** (only active parents of your academy are listed) and the **Student (the child)**.
2. Click **Link Parent**. The page says "<parent> is now linked to <student>." and the pair appears in the list below. A parent may have several children and a child several parents.
3. If the pair is already linked the page says "This parent is already linked to this student." If you click **Link Parent** with a list left empty it says "Choose a parent." or "Choose a student." and sends nothing. If no parent has an account yet it says so: send a Parent invitation first.
4. To end a link click **Remove** beside the pair, then **Yes, remove** (**Keep** cancels). The parent stops seeing the child at once; nothing else changes (invoices already issued stay in the child's record).

The list shows every link, whether it was made here or by a parent invitation with a child.



### 6.5 Classes, tutors and the weekly schedule

Open **Classes** to see every class with subject, code, room, tutor, weekly schedule, the number of students today and **Active** or **Inactive**.

- **Adding:** **+ Add Class**, then **Class Name, Subject, Class Code** (unique in your academy, capitals do not matter), **Room** (optional), **Start Date**, **End Date** (optional) and **Assign Tutor** (only approved, active tutors are offered). Click **Save Class**.
- **Editing:** **Edit**, change, **Save Class**. Dates cannot be moved past an enrollment or a session that already took place.
- **Weekly schedule (screen 15):** **Schedule** on the class opens **Weekly Schedule**. **+ Add Session** adds a row of day, start and end time; the end must be after the start and two sessions cannot overlap on one day. **Save Schedule** reports "Future sessions: N added, N changed, N removed, N kept". Sessions are created only from today onward, at most a year ahead.
- **Tutor subjects:** **Tutors and Subjects** lists approved tutors; type their subjects separated by commas and save.
- **Deactivating:** **Deactivate**, read the question, **Deactivate Class**. Students stay enrolled and history is kept, but no new sessions are scheduled. A deactivated class cannot be edited or switched on again.

### 6.6 Enrollment: list, filters, enrolling, transferring

Open **Enrollment**. Every enrollment is a card with the student, status (**Active, Upcoming, Ended**), class, start and end date and the attendance counts.

- **Filters (screen 17):** **Student name** (type a part of the name), **Class** and **Status**. A line says "Showing 1 of 12 enrollments." or "No enrollment matches these filters."
- **+ Enroll Student:** choose **Student**, **Class**, **Start Date**, optional **End Date**, click **Save Enrollment**. A start after the class started shows the note of screen 20: attendance counts from the start date only.
- **Transfer** (same academy, screen 19): choose **New Class** and **Transfer Date**, **Confirm Transfer**. The old enrollment ends on that date, the new one starts the next day. Attendance and grades stay with the old enrollment.
- Click a student's name to open the student detail (6.7).

### 6.7 Student detail (screen 21)

The page has four sections, chosen with the buttons **Overview, Attendance, Grades, Invoices**.

| Section | Shows |
|---|---|
| Overview | Attendance percent, **Latest Grade**, **Status** (Active, Upcoming, Ended, Not enrolled, Account off), **Amount owed**, the email, every enrollment |
| Attendance | Present and absent counts and a table of date, session and status (newest first, at most 300 rows) |
| Grades | Every grade ever saved. An older value that was replaced carries the word **Replaced** |
| Invoices | Every invoice of the student with status and a link to the invoice page |

### 6.8 A student who changes academy or leaves

An email address belongs to one academy, so Tutomax **cannot move** a student from one academy to another. The safe way is:

1. In the old academy open the student's page, Overview, and click **End enrollments and switch the account off**. Choose **Last day at this academy** and click **Confirm and switch off**.
2. Open enrollments end on that day and the student can no longer sign in. Nothing is deleted: attendance, grades and invoices stay with the old academy. Unpaid invoices stay unpaid and the message tells you the amount.
3. The new academy invites the student with a **different email address** (6.4) and enrolls them.

The last day cannot be earlier than the last enrollment start or the last recorded attendance; the page tells you the earliest allowed day. Switching the account on again has no screen; ask the Platform Admin.

### 6.9 Terms

Open **Terms**. Grades belong to a term. **+ Add Term** asks for **Term name** (unique in your academy, capitals do not matter), **Start Date** and **End Date**; terms cannot overlap ("These dates overlap Term 1 ...") and a term may start the day after another ends. **Edit** changes name or dates. Renaming or moving a term never loses a saved grade. The current term carries the word **Current**. A new academy has no term until you add one, and tutors cannot enter grades without one.

### 6.10 Grade History

Open **Grade History**, choose a **Student** and read every grade ever saved for them: term, class, assessment, score, remark, date and who recorded it. Grades are never overwritten: a change adds a row, and the old value stays with the word **Replaced**.

### 6.11 Fee structures

Open **Fee Structures & Invoices**. The two tabs are **Fee Structures** and **Invoices & Payments**.

1. **+ Add Fee Structure**: **Name**, the class it applies to (or "Academy-wide (once per student)"), **Amount**, **Billing Cycle** (Monthly or Quarterly). Tax is added from your academy's tax rate and copied onto each invoice, so a later change does not alter old invoices.
2. **Edit** changes a fee. **Deactivate Fee** stops new invoices; issued invoices stay. A deactivated fee cannot be switched on again; add a new fee.

### 6.12 Invoices and payments

Invoices are issued by a **command**, not by a button (section 12.4): it creates one invoice per enrolled student and period, without duplicates, and is safe to run twice.

- **Invoices & Payments** lists invoices with counts of Paid, Unpaid and Overdue and a status filter.
- An invoice shows status, period, amounts (subtotal, tax, total) and **Payment Attempts** with date, gateway, reference, amount, result and reason ("No payment attempts yet." when none).
- **Resend Reminder** emails the student about one unpaid invoice (not for a paid one). The email goes to the outbox in this version (section 11).

### 6.13 Reports and CSV

Open **Reports**, then **Generate a Report**:

1. **Report Type:** Attendance or Revenue ("Grade reports are not available yet").
2. **Scope:** Whole academy, One class or One student (a second list asks which).
3. **Period:** Monthly or Quarterly (**Any day in the month / quarter** picks it) or **Custom date range** (**From**, **To**, at most 366 days).
4. Click **Generate Report**.

The attendance report shows sessions, present % and absent % per row. The revenue report shows **Total Billed, Total Collected, Outstanding** and "Of which overdue". An empty period shows the empty-result page (screen 31) with no Export button. **Export CSV** saves a file that opens in Excel with correct columns; names with accents or Urdu letters stay correct.

### 6.14 Notifications and the email preview

The **Notifications** page shows the delivery status of the messages the system sent (absence alerts, fee reminders, report-ready) and, in the tab **Email preview**, every email the demo "sent" with its link or code, because no real inbox exists (section 11). It was built on Day 8 by a teammate: if it still says "Not built yet", it was not finished in time. Linking an existing parent to a child is in 6.4. The page was run in a browser by a second person (see the Sprint Backlog). The wireframe's channel filter is not there because email is the only channel, and the status word is **Sent** (not "Delivered") because the mail service tells us only that it accepted the message.


### 6.15 Settings and audit trail

**Settings & Audit Trail** has two parts.

- **Academy settings:** academy name, currency, tax rate, time zone and the minutes of inactivity before sign-out. Change what you need and click **Save settings**. A new currency or tax rate applies to invoices issued from now on; the time zone decides "today", due dates and report days.
- **Change history:** every change to a fee structure (created, changed, deactivated) and to a setting, with who did it (name and role), when (in the academy's time zone) and the old and new values. Search by text, kind of change and dates. The academy code is recorded as "changed" and its value is never stored. Entries cannot be edited or deleted from the application, and the database itself refuses an update or delete of a row. A change made by a script with nobody signed in (such as the seed) is not recorded.

---

## 7. Tutor guide

After sign-in the menu is **My Schedule, Attendance, Grades**.

### 7.1 My Schedule

Four tiles (**Sessions today, Sessions this week, Active classes, Active students**), the line "Next session:", then **This Week** as cards (a grid on wide screens, a list on phones). **Previous week, This week, Next week** move the week. Click a card for the session page: the roster with **Student** and **Enrollment Status** (Active, Ended, Upcoming, worked out for the date of that session).

### 7.2 Attendance

1. Open the session (**Take Attendance**) or use the menu **Attendance** (this week's sessions up to today).
2. Everyone starts as **Present**. Choose **Present** or **Absent** for each student; **Mark all present** resets.
3. Click **Submit Attendance**. **Attendance Saved** shows the counts; **Correct marks** returns to the sheet. Every change is kept in a history.

A session can be marked from the start of its day. A future session, a cancelled session, an inactive class and a class that is not yours are refused with a sentence ("You're not assigned to this class."). Absent marks later trigger the absence email to the student and the linked parents (section 11).

**Students whose account is switched off** (for example after the academy used Leave, 6.8) are not on the sheet. If a mark for that student was already saved for the session, the row stays so the history is not hidden. If two windows are open on the same session and someone else changed a mark, saving says "Reload the page" instead of overwriting it.

### 7.3 Grades (screens 38 to 40)

1. Open **Grades**. If you teach one active class it is chosen for you; otherwise choose the **Class**.
2. Choose the **Term** (the current term is chosen) and the **Assessment**: "Term grade", an earlier assessment, or **+ New assessment** to type a name such as "Test 1" and click **Use this name**.
3. For each student type a **Score** (0 to 100, at most 2 decimals) and an optional **Remark**. Leave a score empty to grade that student later.
4. Click **Save Grades**. A green message confirms.

**Score range check (screen 39):** a score outside 0 to 100, or not a number, is refused before anything is sent: "Score must be between 0 and 100. Row 3 (Hassan Ali) was rejected. Nothing was saved." and the box is marked. The server checks again, so nothing wrong is ever saved. Correct the row and save again.

**Grades are never overwritten.** Changing a score adds a new row; the old value stays in the student's history. Saving a score that did not change adds nothing.

Click a student's name for **Grade History** (screen 40): every term and every earlier value of the grades **in your own classes**. If your academy has no term yet the page says "Your academy has no term yet. Ask the Academy Admin to add a term". You can grade only your own classes; another tutor's class is refused.

---

## 8. Student guide

After sign-in you land on **Home**; the menu is **Home, Fees, Grades, Alerts** (Alerts is marked "(soon)").

### 8.1 Home

Tiles: **Attendance** (percent of marked sessions present, or "No sessions marked yet"), **Next class**, **Amount due** (or "Nothing to pay", with **Go to Fees**) and **Latest grade**. Below: **Upcoming classes** (today and the next 13 days), **Attendance history** (grouped by term, newest first) and **Ended enrollments**: read-only; attendance and past invoices stay visible, and no new sessions or charges after the end date are shown.

### 8.2 Fees and paying an invoice (test gateway)

1. Open **Fees**. **Amount owed** is the sum of unpaid and overdue invoices; each invoice has **Details** and **Pay Now**.
2. **Pay Now** opens **Pay Invoice**, marked "Sandbox - no real charge".
3. Fill in **Card Number (Test)**, **Expiry** (MM/YY) and **CVC**. Use `4242 4242 4242 4242` (succeeds), `5555 5555 5555 4444` (succeeds), `4000 0000 0000 0002` (declined) or `4000 0000 0000 9995` (insufficient funds). Any other number is declined as "not a test card".
4. **Payment Confirmed** (or **Payment Failed** with the reason; you may try again). The invoice becomes Paid and the receipt email goes to the outbox.

Nothing real is charged: this is a fake gateway (section 11.4). An invoice already paid says "This invoice is already paid. There is nothing to pay."

### 8.3 My Grades (screen 45)

Open **Grades**: every grade saved for you, by term, with the score and remark. A score that was changed later shows the newer one as the current value and the older one with **Replaced**.

### 8.4 Alerts

**Alerts** (in the menu) lists the messages the system sent you: absence recorded, fee reminder, payment received. Unread ones are marked **New**; **Mark as read** clears the mark, **Open** goes to the page the message is about. With nothing yet the page says so. "Sent" means the mail service accepted the message, not that it reached your inbox.

---

## 9. Parent guide

A parent is linked to one or more children by the Academy Admin. After sign-in **Home** shows "Hi, <first name>" and, with several children, a **Choose a child** selector; switching never shows the other child's numbers. For the chosen child you see the same figures as a student (attendance, latest grade, next class, amount due, history, grades, upcoming classes). **Fees** shows the invoices of the linked children and lets you pay them on the test gateway exactly as in 8.2.

If the page says "No child is linked to your account yet. Ask your academy.", ask the Academy Admin to link you (6.4). **Alerts** works as in 8.4 for your own messages. If the Academy Admin removes a link, that child disappears from your selector at once.

---

## 10. Notifications you receive

| Message | Who gets it and when |
|---|---|
| Sign-up code, invitation, password reset | The person concerned, at once |
| Application approved or rejected | The tutor, when the admin decides |
| Absence recorded | The student and the active linked parents, after attendance is submitted with an absence on a recent session, once per absence (not for cancelled sessions, not repeated, not if the mark is corrected before the run) |
| Fee reminder | Students (and parents) 3 days before the due date, and on the day after it; once each. The admin's **Resend Reminder** does not use these up |
| Payment received | The payer, after a successful test payment |
| Your reports are ready | The Academy Admin, in the first 7 days of a month, or when asked |

Each message has a channel (email) and a status (**sent, failed, pending**). A failed message is retried by the command up to 3 times, and the admin can retry one by hand.

---

## 11. How the emails arrive

### 11.1 In this demo

Tutomax does **not** send real email in this version. Every message, including the invitation link, the 6-digit code and the reset link, is written as a small file in the **outbox** folder (`app/backend/outbox/`, or the folder named by `TUTOMAX_OUTBOX_DIR`). The newest file is the newest email. The code is in the field `meta.otp`; invitation and reset links are in the body.

### 11.2 The outbox preview

An Academy Admin (and the Platform Admin) can read the same messages in the browser, so a demo does not need a file browser: **Notifications**, tab **Email preview** (the page is the front of `GET /api/email/outbox`). Each message shows its type, recipient, subject, text and clickable links, newest first, with filters for type and address. An Academy Admin sees only mail for people of their own academy; the Platform Admin sees everything. The preview exists **only while the demo email mode is on**; with a real mail service switched on it is empty on purpose, because it contains one-time codes.

### 11.3 When real email is switched on

The code for a real mail service (Brevo) is written and ready. It needs a Brevo key and one verified sender address, which only the owner can supply (section 12.2). With them set, messages go to real inboxes, and the outbox stops being written.

### 11.4 What the demo does not do, and why

| Not done | Why |
|---|---|
| **Real email** | Needs the owner's Brevo account, key and a verified sender. Without them nothing leaves the laptop. The adapter was run only against a mocked server. Everything that "sends an email" writes to the outbox instead |
| **PostgreSQL** | Needs a database server that nobody has installed. Tutomax runs on SQLite (one file). The migrations and the settings for PostgreSQL exist but were never run on a server; the test run on PostgreSQL is still to do |
| **Real card payments** | Needs a payment provider account (Paddle sandbox keys) that only the owner can open. The only gateway is a fake: it shows a card form and accepts the test numbers in 8.2. **It must not be open to real users**, because anyone can "pay" with a test card |
| Scheduled jobs | Invoices, reminders and absence alerts are run by commands (section 12.4). Nothing runs them by itself on this laptop |
| A real phone, a screen reader | The pages were checked in a desktop browser at phone width and with an automated accessibility tool; nobody tried a real phone |

---

## 12. Appendix: for the person installing Tutomax

Ordinary users can skip this section.

### 12.1 Start the demo

Follow `README.md`: first `python -m pip install -r app/backend/requirements.txt` and `npm install` in `app/frontend`; then `.\dev.cmd` starts the API on port 8000 and the pages on http://localhost:5173. `.\dev.cmd -Reset` rebuilds the demo database. The seed creates demo academies and accounts with one shared development password (see `app/backend/app/seed.py`; it is not printed here). Never run the seed on a real database.

### 12.2 Settings for a real launch

`docs/launch-checklist.md` lists them: a long `TUTOMAX_SECRET_KEY`, `TUTOMAX_COOKIE_SECURE=1`, `TUTOMAX_FRONTEND_URL`, `EMAIL_BACKEND=brevo` with `BREVO_API_KEY` and `BREVO_SENDER`, `TUTOMAX_DATABASE_URL` for PostgreSQL, and the demo mode off.

### 12.3 An empty database and the first Platform Admin

From `app/backend`: `python -m app.platform.create_admin --email you@example.test --name "Your Name"` (it asks for the password). Then sign in at `/login`, onboard an academy (5.2), take the invitation link from the outbox (11) and continue as the academy admin. This is the order the Sprint 2 demo walks: Platform Admin, academy, admin, tutor sign-up and approval, class and schedule, students and parents, attendance, fees, payment on the test gateway, reports.

### 12.4 Commands that must be run

From `app/backend`:

| Command | What it does | How often |
|---|---|---|
| `python -m app.billing.generate` | Issues the invoices of the current period, without duplicates | Daily (safe to repeat) |
| `python -m app.notifications.send` | Sends absence alerts, fee reminders (3 days before the due date and after it), report-ready notices and retries failed ones | Hourly |

A `--date YYYY-MM-DD` option exists for both and **really sends and records**; use it only on a test database.

### 12.5 Sessions in a demo

Sessions are created from **today** onward, so a class made for the demo needs a weekly session on today's weekday before attendance can be taken.

---

## 13. Not built, cut, or known limits

- **Not built:** a grade trends report (screen 29) and a grades column in reports; PDF export; charts in reports; a Platform Admin page of the audit trail across all academies and a user detail page with Save Changes and Deactivate (the Users list is read-only); a notification bell with a dropdown on the dashboard; a revenue chart and Recent Activity table on the dashboard; a second notification channel; moving a student between academies (only "leave and invite again", 6.8); deleting a term; switching a deactivated student or class on again.
- **Login lockout:** fixed on Day 8: the attempt is counted before the password is checked, so a burst of 30 wrong guesses lets exactly 5 be checked. The price: while an address is locked even the right password is refused for 15 minutes.
- **Limits:** the per-IP limits are now stored in the database and survive a restart; only the "no live code" counter for unknown addresses is still in memory; two requests at the same instant can pass some checks together on SQLite; times of grade rows are shown as dates only.
- **Never checked by anyone:** real email, a real card, PostgreSQL, a real phone, a screen reader.

---

## 14. Troubleshooting and FAQ

| What you see | What to do |
|---|---|
| Incorrect email or password. Please try again. | Check spelling and caps lock, or use **Forgot password?** |
| Too many attempts. Try again in 15 minutes. | Wait, or reset the password |
| That code is not correct or has expired. | Re-type it or click **Resend code** (wait for the countdown) |
| This link has expired or was already used. | Ask for a new invitation, or **Request a new link** for a password reset |
| Score must be between 0 and 100. | Correct the highlighted row; nothing was saved |
| Your academy has no term yet. | Ask the Academy Admin to add a term under **Terms** |
| That academy code is not valid. | Check the code with the academy; it may have been replaced |
| You're not assigned to this class. | A tutor can mark attendance and enter grades only for their own classes |
| Nothing to pay | No unpaid invoice |
| Not built yet | The screen does not exist in this version (section 13) |

**I did not receive an email.** In this version no email reaches an inbox. Ask the installer to read the outbox, or open **Notifications**, **Email preview** as an admin (section 11).

**Can a student be in two academies?** No. One email is one account in one academy. Use a second address (6.8).

**I marked the wrong student absent.** Open the session, **Correct marks**, change and **Submit Attendance** again. The history keeps both.

**I entered a wrong grade.** Enter the right score and save. The wrong value stays in the history marked **Replaced**; it is never deleted.

---

## 15. Glossary

| Term | Meaning |
|---|---|
| Academy | A tutoring business using Tutomax. Its data is kept apart from every other academy |
| Academy code | The 8-character code a tutor uses to sign up for an academy |
| Assessment | A named grade within a term, for example Test 1 or Term grade |
| Current term | The term that contains today's date |
| Enrollment | A student's place in a class, with start and end dates |
| FakeGateway | The test payment provider that accepts test card numbers and charges nothing |
| Join request | A tutor's sign-up waiting for the Academy Admin's approval |
| Outbox | The folder (and the preview page) that holds every email of the demo |
| OTP | The 6-digit one-time code sent to your email |
| Replaced | The label on a grade value that was changed later |
| Term | A period (for example Term 1) to which attendance and grades belong |

## 16. Screenshots at laptop, tablet and mobile size

Each screen below is shown at three widths: laptop (1280 px), tablet (768 px) and mobile (360 px). All 205 screenshots, one per screen and size, are in the folder `7_User_Manual_screenshots` with an `INDEX.md` that lists every wireframe number. The data in them is made-up demo data.

![Login on a laptop](../screenshots/01-login-laptop.png)

![Login on a tablet](../screenshots/01-login-tablet.png)

![Login on a mobile](../screenshots/01-login-mobile.png)

![Admin dashboard on a laptop](../screenshots/09-admin-dashboard-laptop.png)

![Admin dashboard on a tablet](../screenshots/09-admin-dashboard-tablet.png)

![Admin dashboard on a mobile](../screenshots/09-admin-dashboard-mobile.png)

![Users and invitations on a laptop](../screenshots/11b-users-and-invitations-laptop.png)

![Users and invitations on a tablet](../screenshots/11b-users-and-invitations-tablet.png)

![Users and invitations on a mobile](../screenshots/11b-users-and-invitations-mobile.png)

![Classes list on a laptop](../screenshots/12-classes-list-laptop.png)

![Classes list on a tablet](../screenshots/12-classes-list-tablet.png)

![Classes list on a mobile](../screenshots/12-classes-list-mobile.png)

![Build schedule on a laptop](../screenshots/15-build-schedule-laptop.png)

![Build schedule on a tablet](../screenshots/15-build-schedule-tablet.png)

![Build schedule on a mobile](../screenshots/15-build-schedule-mobile.png)

![Enrollment list on a laptop](../screenshots/17-enrollment-list-laptop.png)

![Enrollment list on a tablet](../screenshots/17-enrollment-list-tablet.png)

![Enrollment list on a mobile](../screenshots/17-enrollment-list-mobile.png)

![Fee structures on a laptop](../screenshots/22-fee-structures-laptop.png)

![Fee structures on a tablet](../screenshots/22-fee-structures-tablet.png)

![Fee structures on a mobile](../screenshots/22-fee-structures-mobile.png)

![Invoices list on a laptop](../screenshots/24-invoices-list-laptop.png)

![Invoices list on a tablet](../screenshots/24-invoices-list-tablet.png)

![Invoices list on a mobile](../screenshots/24-invoices-list-mobile.png)

![Attendance report on a laptop](../screenshots/28-attendance-report-laptop.png)

![Attendance report on a tablet](../screenshots/28-attendance-report-tablet.png)

![Attendance report on a mobile](../screenshots/28-attendance-report-mobile.png)

![Notification status on a laptop](../screenshots/32-notification-status-laptop.png)

![Notification status on a tablet](../screenshots/32-notification-status-tablet.png)

![Notification status on a mobile](../screenshots/32-notification-status-mobile.png)

![Attendance entry on a laptop](../screenshots/35-attendance-entry-laptop.png)

![Attendance entry on a tablet](../screenshots/35-attendance-entry-tablet.png)

![Attendance entry on a mobile](../screenshots/35-attendance-entry-mobile.png)

![Grade entry on a laptop](../screenshots/38-grade-entry-laptop.png)

![Grade entry on a tablet](../screenshots/38-grade-entry-tablet.png)

![Grade entry on a mobile](../screenshots/38-grade-entry-mobile.png)

![Home student on a laptop](../screenshots/43-home-student-laptop.png)

![Home student on a tablet](../screenshots/43-home-student-tablet.png)

![Home student on a mobile](../screenshots/43-home-student-mobile.png)

![Home parent with child selector on a laptop](../screenshots/43b-home-parent-with-child-selector-laptop.png)

![Home parent with child selector on a tablet](../screenshots/43b-home-parent-with-child-selector-tablet.png)

![Home parent with child selector on a mobile](../screenshots/43b-home-parent-with-child-selector-mobile.png)

![Invoice list on a laptop](../screenshots/48-invoice-list-laptop.png)

![Invoice list on a tablet](../screenshots/48-invoice-list-tablet.png)

![Invoice list on a mobile](../screenshots/48-invoice-list-mobile.png)

![Alerts history on a laptop](../screenshots/52-alerts-history-laptop.png)

![Alerts history on a tablet](../screenshots/52-alerts-history-tablet.png)

![Alerts history on a mobile](../screenshots/52-alerts-history-mobile.png)

![Alerts empty on a laptop](../screenshots/53-alerts-empty-laptop.png)

![Alerts empty on a tablet](../screenshots/53-alerts-empty-tablet.png)

![Alerts empty on a mobile](../screenshots/53-alerts-empty-mobile.png)

![Logout confirmation on a laptop](../screenshots/64-logout-confirmation-laptop.png)

![Logout confirmation on a tablet](../screenshots/64-logout-confirmation-tablet.png)

![Logout confirmation on a mobile](../screenshots/64-logout-confirmation-mobile.png)

