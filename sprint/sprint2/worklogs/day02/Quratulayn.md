## Qurat ul Ain, Day 2 (Fri 27 Nov 2026)
**Done:**
- S2-10: `GET /api/admin/dashboard` (new package `app/backend/app/admin/`, router added in `main.py`), counts as contract 12.1, own academy only. Tiles connected (`src/admin/api.ts`, `Dashboard.tsx`, `DashboardView.tsx`): loading text, error with **Try again**, empty state of screen 10 when there is no active class. Billing tiles stay a dash.
- S2-09 slice (contract 12.3): `GET /api/admin/tutors`, list, detail, create (201), edit, `PUT .../tutor`, deactivate. Codes unique ignoring capitals; new class dates must keep existing enrollments and sessions inside; deactivated class is read-only; a deactivated current tutor does not block other edits. No model change, so no migration.
- Contract v0.9: 12.1 and the classes part of 12.3 marked Built with these details.
- User Manual additions: unfinished sign-up (sign-in says "Incorrect email or password", sign up again, 5 codes an hour), academy suspension, Javeria's three Day 1 corrections, admin dashboard figures, status table.
- Second-person runs of S2-05 and S2-06 (below). I edited no file of theirs.

**Tests/verification (real runs):**
- Backend `python -m pytest -q`: **504 passed**, 0 failed, 311 s (includes my new `test_admin_dashboard.py` and `test_admin_classes.py`; teammates were working at the same time).
- Frontend `npm test` **178 passed** (7 files), `npm run build` passes. Earlier runs while I and Maneeha were editing: first, 1 failure in her `auth-pages.test.tsx` caused by my change (a second alert on the admin dashboard); I made my load error a status message instead of editing her test. Next run, 1 timeout in `platform.test.tsx` ("Loading academies..."); it passed when re-run alone and in the final run. I read it as a slow laptop, not proven.

**Second-person run of S2-05 and S2-06**
Headless Chromium driven by my own script over DevTools (not the Chrome tools), real pages through the Vite proxy (5262), uvicorn on 8062, new seeded scratch database and private outbox, per-IP limits **on**. Widths 360 and 1280. Database rows and emails checked by the script. Final run: **83 of 84 checks passed**; the one failure was my script's mistake (it expected the address `/teacher/schedule`; My Schedule lives at `/teacher/dashboard` and did open). Two earlier runs stopped on my script (wrong way of reading the code from the email; waiting for a name that is inside a field).

| Step | What I did | What I found |
|---|---|---|
| Login link | `/login` at both widths | "Teacher? Sign up with your academy code" opens `/signup`; old "No self sign-up" text gone |
| Form | Looked, submitted empty, Tab and Enter only | Six fields, no role; each field message shows; focus order follows the form, Enter submits |
| LinkedIn | Company page address | Refused with the message, nothing created |
| Wrong code | `ZZZZ9999` | Exact CR-01 message in the alert and under the field, typed values kept, no account, no email |
| Suspended code | Suspended Northside as a new Platform Admin, then signed up by API | Same invalid-code answer, nothing created or sent |
| Valid code | Lower case with spaces | Code page with the approval message; row is tutor, pending, unverified, address stored as `https://www.linkedin.com/in/...` |
| Role | `role` and `status` sent by API | Ignored: tutor, pending |
| Code step | Wrong code, then the right one | "attempts left" message; then `/pending` |
| Waiting | Check again; opened 7 other addresses; 5 tutor and admin APIs; sign out and in | "Still waiting"; always back to `/pending`; APIs 403 `account_pending`; `/me` academy null |
| Privacy | Searched 44 API replies the applicant's browser got, and the applicant's email | Academy name in none |
| Admin side | Dashboard count before and after the code | 0 before, 1 after |
| Existing email | Seed tutor's address with another academy's code | Same screen, no second account, password and academy unchanged, one notice email with no code and no academy name; a guessed code gives "4 attempts left"; owner still signs in |
| Unfinished sign-up | Sign in before the code, then sign up again | 401, "Incorrect email or password"; old code refused, new one works |
| Rate limit | Repeated sign-ups | The 11th request from the IP answers 429, page says to try again in 60 minutes |
| Invitation | Admin of a newly onboarded academy invites a tutor and a student | Only the tutor (not student or Academy Admin) is asked for LinkedIn; empty and look-alike domain refused; API without it 422 and the link stays usable; valid `pk.` address accepted, code, teacher dashboard, account active; used link refused |
| Decision (**simulated**) | S2-07 does not exist, so I changed the database row by hand | "Approved": Check again opens My Schedule with zeros. "Rejected" (row deleted): Check again ends on sign-in |
| Layout, errors | Every screen visited above | No sideways scroll, no control under 24 px; no page script errors; no traceback in the API log. I looked at 360 px screenshots of seven screens |

**PO decision: S2-05 accepted. S2-06 accepted.** The owners may set them to Done in their state files (S2-05: Javeria; S2-06: Maneeha). The criteria about approve, reject, regenerate and the admin seeing the profile on a request belong to S2-07 and are **not** covered by this acceptance.
- Not covered: real phone, screen reader, response timing for new against registered addresses, a code replaced by Regenerate, real email.
- Not blocking: after an unfinished sign-up the sign-in page gives no hint to sign up again (one line, as ARJ suggested, would help; goes to Maneeha). For a registered address the code page says a code was sent although only the notice goes out: I keep the wording, the screens must look the same.

**S2-10: Done.** Maneeha's written run (her worklog) passed all criteria on my files as saved at 00:44; my last change to `src/admin/**` was 00:42, and the classes API added afterwards does not change the dashboard. Her findings: (1) no revenue chart or recent activity and a different subtitle than screen 09: accepted, those need billing and activity data, and "what's happening this week" would promise what is not shown; (2) tall menu on phones: kept; (3) the empty-state wording when all classes are deactivated: matches 12.1, I look at it with the Classes page.

**PO answers:** pending sign-ups are not told about a suspension: agreed (CR-01 rule 6).
**Problems hit:** two shell commands failed (heredoc quoting; the social-address guard stopped a script edit that contained a profile address, so I made that edit with the editor, as the protocol says). One stray helper script landed in the project root; I deleted it.
**Not done / limits:** S2-09: no tutor subjects (`subjects` is always empty), no schedule or session creation, no class or enrollment page, no reactivation; two codes differing only in capitals saved in the same instant could both pass. The classes API was checked live only for tutors, create, duplicate code, edit, other academy 404 and deactivate; no teammate has run it. S2-03 stays In Review: Javeria runs it today and I changed the manual at 00:55, so her run should use that version. S2-02 second-person run (Maneeha asked) not done.
**Blocked on:** None
**Asks (for teammates):**
- Javeria: mark S2-05 as you see fit from the run above. S2-07: reuse `pending_join_requests_query` in `app/admin/dashboard.py` so list and count agree. Check you read the 00:55 manual.
- Maneeha: S2-06 accepted. Optional login hint for unfinished sign-ups. I run S2-02 on Day 3.
- Abdul Rehman Javaid: contract is v0.9 (12.1 and 12.3 edited by me). Enrollment screens will use your 12.4 as it is. Daily numbers: my state is S2-10 Done, S2-09 6 left.
**Plan for tomorrow:** tutor subjects (with a migration) and the weekly schedule that creates sessions, class list and form pages (S2-09); S2-02 run; start of grades screens only if ARJ's term model is there (S2-18).
**Hours:** all four Day 2 items, more than the planned 4 hours
