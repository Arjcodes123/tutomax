# Screenshots, Sprint 2 (final)

Taken by `app/frontend/e2e/conformance.spec.ts` in headless Chromium on a fresh seeded demo database (made-up people and data only, no real accounts, no keys), full page, at laptop 1280, tablet 768 and mobile 360 pixels wide.
File name: `<wireframe number>-<screen>-<size>.png`. The number is the screen number of the wireframes; the role is the person signed in.

| No | Screen | Signed in as | Files | Note |
|---|---|---|---|---|
| 01 | Login | anon | 3 |  |
| 02 | Login, invalid credentials | anon | 3 |  |
| 03 | Forgot password | anon | 3 |  |
| 04 | Reset password (opened from the emailed link, here an expired one) | anon | 3 |  |
| 05 | Accept invitation | anon | 3 |  |
| 06 | Invitation link expired | anon | 3 |  |
| 07 | Session timeout | anon | 3 |  |
| 08 | Access denied | anon | 3 |  |
| 09 | Admin dashboard | admin | 3 |  |
| 10 | Dashboard, empty academy | admin | 3 | Needs an empty academy: checked in the demo-path run (demo-path.spec.ts), not on the seeded data. |
| 11 | Notifications dropdown (bell) | admin | 3 | Not built: there is a Notifications page, no bell with a dropdown. |
| 11b | Users and invitations (invite screen) | admin | 3 |  |
| 12 | Classes list | admin | 3 |  |
| 13 | Add class | admin | 3 |  |
| 14 | Assign tutor | admin | 3 |  |
| 15 | Build schedule | admin | 3 |  |
| 16 | Deactivate class | admin | 3 |  |
| 17 | Enrollment list | admin | 3 |  |
| 18 | Enroll student | admin | 3 |  |
| 19 | Transfer student | admin | 3 |  |
| 20 | Enroll, mid-term start date | admin | 3 | Same form as 18; the UC-2 explanatory note is not on the page. |
| 21 | Student detail / history | admin | 3 |  |
| 22 | Fee structures | admin | 3 |  |
| 23 | Add fee structure | admin | 3 |  |
| 24 | Invoices list | admin | 3 |  |
| 25 | Invoice detail | admin | 3 |  |
| 26 | Invoices, overdue filter | admin | 3 | No bulk "resend to all" button (wireframe has one). |
| 27 | Reports, select | admin | 3 |  |
| 28 | Attendance report | admin | 3 |  |
| 29 | Grade trends report | admin | 3 | Cut by the Product Owner on Day 5 (attendance and revenue only). |
| 30 | Revenue report | admin | 3 |  |
| 31 | Report, empty result | admin | 3 |  |
| 32 | Notification status | admin | 3 |  |
| 33 | My Schedule, weekly | tutor | 3 |  |
| 34 | Session detail / roster | tutor | 3 |  |
| 35 | Attendance entry | tutor | 3 |  |
| 36 | Attendance saved | tutor | 3 | The "Attendance Saved" panel shows only right after Submit (walked in demo-path.spec.ts); a sheet opened later shows the marks with "already submitted". |
| 37 | Attendance, access denied | tutor | 3 |  |
| 38 | Grade entry | tutor | 3 |  |
| 39 | Grade entry, invalid score | tutor | 3 |  |
| 40 | Grade history of a student | tutor | 3 |  |
| 41 | My Schedule, mobile | tutor | 3 |  |
| 42 | Login (student / parent) | anon | 3 |  |
| 43 | Home, student | student | 3 |  |
| 43b | Home, parent with child selector | parent | 3 |  |
| 44 | Attendance history | student | 3 |  |
| 45 | Grades detail | student | 3 |  |
| 46 | Upcoming classes | student | 3 |  |
| 47 | Ended enrollment | student | 3 | Shown only for a student with an ended enrollment; the seed gives that to Hira Noor, not to Zain. |
| 48 | Invoice list | student | 3 |  |
| 49 | Pay invoice (test mode) | student | 3 | The invoice is the first of the academy; it may belong to another student (then the page says so). |
| 50 | Payment confirmed | student | 3 | Reached only after paying; walked in demo-path.spec.ts. |
| 51 | Payment failed | student | 3 | Reached only after a declined card; walked in demo-path.spec.ts. |
| 52 | Alerts history | student | 3 | Contract 23: label, one sentence, date and "Sent" per alert; the wireframe shows label and status only. |
| 53 | Alerts, empty | student | 3 | The empty list is served by a route mock in the browser (the seeded student has alerts); the real empty answer is checked in Vitest. |
| 54 | Platform Admin login | anon | 3 | One login page for every role (the wireframe has /platform/login). |
| 55 | Academy list | platform | 3 |  |
| 56 | Onboard academy | platform | 3 |  |
| 57 | Academy detail | platform | 3 |  |
| 58 | Suspend academy | platform | 3 |  |
| 59 | Platform users | platform | 3 |  |
| 60 | Platform user detail | platform | 3 | Needs a user row opened; see the 59 result. |
| 61 | System health | platform | 3 |  |
| 62 | Audit trail | platform | 3 |  |
| 63 | Audit entry detail | platform | 3 | Needs a row opened; see the 62 result. |
| 64 | Logout confirmation | admin | 3 |  |
| 65 | 404 | anon | 3 |  |
| 66 | Loading state | admin | 3 | Too short to catch reliably; seen in code (aria-busy text). |

Notes: 52 shows the alerts of the seeded student (one absence alert, made by the notification command on the demo data). 53 is the same page with an empty list served by a browser route mock. 64 is the dialog open on the admin dashboard (the grey shade covers the first screen height only, because the image is a full-page capture). Screens 10, 11, 47, 50, 51 and 66 cannot be reached on the seeded database or are not built; their rows say why and their files show the page the browser reached. Final run: 204 of 204 page states pass (68 screens at 3 sizes: no sideways scrolling, no tap target under 24 px, axe WCAG A and AA with no violation).
