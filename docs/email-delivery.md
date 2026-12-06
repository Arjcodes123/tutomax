# Email delivery: how it works, why the demo uses an outbox, and how to switch to real email

Written by Javeria (Developer), Sprint 2 Day 8. Contract sections 21 and 22 in `docs/api-contract.md` describe the routes.

**Status, said plainly:** the Brevo adapter is built and tested against a **mocked** Brevo only. It has never sent a real
email, because the owner has no Brevo account and key yet (story S2-20 is Blocked on that). Everything below the line
"Owner's steps" is what is left, and it is five minutes of the owner's time.

## 1. Which emails the system sends

| Email (`kind`) | When | Link inside (frontend page) |
|---|---|---|
| Sign-up code (`otp`) | tutor signs up with an academy code, or an invited person accepts | none (a 6 digit code) |
| Invitation (`invite`) | Academy Admin invites a tutor, parent or student; Platform Admin onboards an academy | `/invite/accept?token=...` |
| Password reset (`password_reset`) | "Forgot password" | `/reset-password?token=...` |
| Account exists notice (`signup_notice`) | someone signs up with an address that already has an account | `/login`, `/forgot-password` |
| Finish sign-up (`signup_unfinished`) | reset asked for an account that never entered its code | `/signup` |
| Application approved (`join_approved`) | Academy Admin approves a tutor | `/login` |
| Application rejected (`join_rejected`) | Academy Admin rejects a tutor (no academy name on purpose) | none |
| Fee reminder (`invoice_reminder`) | automatic (due within 3 days, overdue) or the admin's button | `/login` |
| Absence alert (`attendance_alert`) | a student is marked absent; goes to the student and linked parents | `/login` |
| Payment receipt (`payment_receipt`) | a payment succeeded; goes to the payer | `/home/fees` |
| Report ready (`report_ready`) | 1st to 7th of a month, and the admin's button | `/admin/reports`, `/admin/reports/<type>` |

A test (`tests/test_email_flows.py`) checks that the link in every one of these emails is a page that exists in
`app/frontend/src/App.tsx` and the admin portal.

## 2. How an email travels

```
event in the app (invite, sign-up, payment, reminder ...)
   -> EmailService.send_safe(message)            app/email/service.py
   -> the chosen backend, picked by EMAIL_BACKEND:
        console  (default)  writes one JSON file to the outbox folder; nothing leaves the computer
        brevo               POST https://api.brevo.com/v3/smtp/email  with header  api-key: <BREVO_API_KEY>
                            body: sender {email: BREVO_SENDER}, to, subject, textContent
   -> Brevo accepts it (HTTP 201 and a messageId)  ... or refuses it
   -> Brevo's mail servers deliver it to the recipient's mail provider -> inbox (or spam)
```

Two facts that matter:

- **201 from Brevo means "Brevo accepted it", not "it reached the inbox".** That is why the admin screen says **Sent**, not
  "Delivered" (the wireframe says Delivered; we cannot know the inbox). Real inbox status would need Brevo's webhooks or
  event API, which is not built.
- **Brevo only sends from a verified sender address** (or a verified domain). An unverified sender is refused.

### What happens when sending fails
The app never answers with a server error because mail failed:

| Where | What the user sees | How it is fixed |
|---|---|---|
| Invitation | the invitation exists, `email_sent: false`; the admin is told | invite the address again (or Resend on the list) |
| Sign-up / reset / resend code | the same neutral answer as always (no leak) | press Resend, or ask again |
| Approval | the person is approved, `email_sent: false` | tell them yourself |
| Reminders, alerts, receipts, report notices | a row in **Admin > Notifications** with status **Failed** | **Send again** button, and the command `python -m app.notifications.send` retries by itself after 15 minutes, 3 tries in all |

Only the failure code and the HTTP status are logged (never the key, the address, the text or the response body).

## 3. Why the demo uses the outbox and not real email

1. **No key exists yet.** Real sending needs the owner's Brevo account, which we do not have. Faking a success would be dishonest.
2. **The demo data is made up** (`example.test` addresses). Real email to those addresses goes nowhere, and Brevo may count them as bounces against the owner's free account.
3. **The emails carry one-time codes and links.** A demo must show them to the audience. An inbox on stage is slow and
   unreliable; the outbox page is instant and repeatable.
4. **Nothing can go to a real person by accident** while we rehearse (reminders, absence alerts to parents).

So by default `EMAIL_BACKEND=console`, and every email is a small JSON file in the outbox folder
(`app/backend/outbox`, or the folder in `TUTOMAX_OUTBOX_DIR`). To **show** them there is a page:

- **Academy Admin:** menu **Notifications**, tab **Email preview** (`/admin/notifications?tab=email`). Lists every message of
  the academy, newest first: kind, recipient, subject, the full text (open "Read the message") and the links inside. Filter by kind.
  The tab **Delivery status** shows the sent / failed / pending table with **Send again**.
- **API:** `GET /api/email/outbox` (Academy Admin: own academy only; Platform Admin: everything). Contract 21.
- With `EMAIL_BACKEND=brevo` the page says that mail goes through the real service and shows no messages, so a real
  system never exposes codes and reset links in a web page. The route refuses to read the folder in that mode.

Demo walk (about 3 minutes), nothing but the app: sign up as a tutor with the academy code (wrong code first: the message
"That academy code is not valid..."), open **Email preview** and read the sign-up code, enter it, approve the tutor in
**Join Requests**, see the approval email, invite a student and a parent, open the invitation link from the preview, record an
absence and run `python -m app.notifications.send` to show the alert, pay an invoice to show the receipt.

## 4. Owner's steps to switch to real email (about 5 minutes)

You need: a Brevo account (free plan is enough), one address you can open the mail of (it will be the sender), and the
laptop that runs the app.

1. **Account.** Go to brevo.com, create a free account, confirm your own email address.
2. **Sender.** In Brevo: *Senders, Domains & Dedicated IPs* > *Senders* > *Add a sender*. Use an address you control. Brevo mails
   that address; click the link in it. The sender must show as **active/verified**. (A free webmail address as sender can land in
   spam; for a launch, verify a domain instead. For the demo to your examiner, a verified personal address is fine.)
3. **Key.** In Brevo: *SMTP & API* > *API Keys* > *Generate a new API key*. Copy it once. If Brevo shows
   *Security > Authorised IPs* as active, either add this computer's public IP or switch it off, otherwise Brevo answers 401.
4. **Tell the app** (PowerShell, in the window where you will start the app; the key is typed hidden and never saved in a file):
   ```
   $env:EMAIL_BACKEND = 'brevo'
   $env:BREVO_SENDER  = 'the-verified-sender@yourdomain.example'
   $k = Read-Host 'Brevo API key' -AsSecureString
   $env:BREVO_API_KEY = [System.Net.NetworkCredential]::new('', $k).Password
   ```
5. **Test** (from `app/backend`, same window):
   ```
   python -m app.email.check                     # shows what is set and what is missing, sends nothing
   python -m app.email.check --verify            # asks Brevo: does the key work, is the sender active?
   python -m app.email.check --to you@yourmail.example   # sends ONE real test email
   ```
   Exit code 0 and "Sent. Reference: <...>" means Brevo accepted it; look in your inbox (and spam).
6. **Start the app** in the same window (`.\dev.cmd` from the project folder) and invite yourself from **Users & Invitations**
   with a real address of yours. The invitation arrives in your inbox; its link opens the accept page.
7. **Write down the result** (a worklog line with the date and the Brevo `messageId` from step 5) and tick S2-20 in the backlog.
   That written inbox test is what S2-20 needs to be Done; nobody can do it for you.

Set `TUTOMAX_FRONTEND_URL` to the public address of the site when you deploy, because every link in every email is built
from it (the default is `http://localhost:5173`).

### If it does not work
| Message from `app.email.check` | Meaning | Fix |
|---|---|---|
| `BREVO_API_KEY is empty` / `BREVO_SENDER is empty` | variables are not set in this window | repeat step 4 in the same window that runs the command |
| `Brevo refused the key (HTTP 401/403)` | wrong key, key revoked, or an authorised-IP list | step 3 |
| `... is not in your Brevo senders` | sender address not added | step 2 |
| `... not verified/active yet` | you did not click Brevo's verification mail | step 2 |
| `SEND FAILED: Brevo rejected the message (HTTP 400)` | usually the sender is not valid for this account | step 2; check the spelling |
| `SEND FAILED: Brevo request failed: ConnectError` | no internet, or a firewall | check the connection |
| Accepted, but nothing in the inbox | spam folder, or a free webmail sender | look in spam; verify a domain |

## 5. What is tested and what is not

- **Tested (no network):** the adapter's request shape and every error path (`tests/test_email_brevo.py`, 18 tests); the
  check command with a mocked Brevo including `--verify` and failures (`tests/test_email_check.py`); a refusing Brevo at invite,
  sign-up code and reset gives no server error; the outbox route and its academy scoping (`tests/test_email_outbox.py`); every
  email and its link, end to end (`tests/test_email_flows.py`); retry (`tests/test_notifications_admin.py`).
- **Not tested, because it needs the owner:** a real send, the real Brevo response body, the free plan's daily limit (check
  the number in your Brevo dashboard), spam placement, the `/v3/senders` answer shape used by `--verify` (written from the
  documentation; if Brevo changes it, `--verify` may report a false problem while `--to` still works).
- **Not built:** a second channel (FR-6.4, for example SMS or WhatsApp), Brevo delivery webhooks, per-user unsubscribe,
  HTML templates (plain text only).
