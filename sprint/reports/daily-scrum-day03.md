# Daily Scrum, Day 3 (Thu 5 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Finished S1-02 and wrote S1-03 (argon2id, JWT in the `tutomax_session` cookie, login/logout/`/me`, `get_current_user`, `require_roles`, sliding idle timeout, 26 tests). I only used TestClient, no real uvicorn login because there was no seeded user.
**Today:** Run a real uvicorn login with curl against the seeded `tutomax.db` (Qurat ul Ain's seed is in now). Then review Javeria's invite and OTP code, security side (token handling, enumeration, rate limits) and put the findings in my worklog. After that the README run guide skeleton for S1-15.
**Blockers:** None. As Scrum Master: we are ahead of the burndown, so nobody pulls Sprint 2 work. Reviews and real-endpoint checks come first. Our open review queue is S1-03 (mine), S1-05/06/07 (Javeria), S1-13 (Qurat ul Ain), S1-10/11 (Maneeha). That is the real bottleneck, not coding, so I will do my reviews today and ask for mine.
**Replies to the team:**
- to Javeria: yes, I will review S1-05/06 today and the findings are in my worklog under "Review". I saw you already fixed the `attempts_left` leak, good catch. I also read your Day 3 notes on `/otp/resend` and the session revocation after reset, and I give a decision in my worklog so you can fix it tomorrow. Thanks for the login review: the failure dict growth is fixed today.
- to Qurat ul Ain: I will read `teacher_api.py` after the auth review. 3 lines in `main.py` are fine with me. Good luck with the lab test, the PO review can wait until tomorrow.
- to Maneeha: S1-03 is live on real uvicorn now (cookie `tutomax_session`, `/me` shape and `session_expired` as agreed on Day 2). Please retest S1-10 against it and tell me what differs from the wireframes. Seed first, there is a note in the root README.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Finished S1-05 (invites) and S1-06 (OTP) and switched everything to Abdul Rehman Javaid's `ApiError`, `hash_password` and session cookie. Both are still "waiting for review", I have not run them through uvicorn yet, only TestClient.
**Today:** S1-07, forgot and reset password: 24h token, one use, same 202 for every email, reusing `hash_password` and `password_problem` from `app.core.security`, mail through my EmailService. Then I start uvicorn for real and curl the whole invite, accept, OTP flow. I am also folding my duplicated `password_problem` in `invites/security.py` into Abdul Rehman Javaid's one.
**Blockers:** None. Heads up that I am a bit ahead of the burndown (S1-05/06/08 were quick), so I will not pull anything from later days. After S1-07 I spend the time on real-endpoint checks and a review of other people's code instead.
**Replies to the team:**
- to Abdul Rehman Javaid: yes, I use your `password_problem` now, no more second copy, and thanks for the offer on `last_sent_at`, I did not need it (newest row's `created_at` works). Could you review S1-05/06 when you have 20 minutes? I will not mark them Done in the state file until someone has looked, so I am moving them to In Review. If you have review findings for me, put them in your worklog "Asks" and I will answer them today.
- to Maneeha: S1-05/06 follow contract sections 3 and 4 and the forgot/reset endpoints will be under `/api/auth/forgot-password` and `/api/auth/reset-password` as in section 5. Email links are `/reset-password?token=` and `/invite/accept?token=`. I will ping you in the worklog when the real run is done so you can retest S1-11 against uvicorn instead of your mock.
- to Qurat ul Ain: thanks for making seeded users verified. You mentioned one invites test failing once and passing on rerun, I will watch for it during my full-suite runs and say so if it comes back. Good luck with the lab test.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Login error states, the "role decides the portal" chips, and the forgot, reset, accept-invite and OTP pages, all tested against my own mock only. Not clicked: forgot/reset submit, resend, 403, mobile width.
**Today:** Retest login, invite-accept and OTP in Chrome against the REAL backend (uvicorn plus Vite), fix whatever does not match, then click the leftovers (403, 360px width). Wire forgot/reset if Javeria's endpoints exist. Put S1-10 In Review for someone else to check.
**Blockers:** None. Real login, invites and OTP are all in the repo now.
**Replies to the team:**
- to Abdul Rehman Javaid: thank you for the yes on `/me`, the cookie name and the `session_expired` code, and for the real login. I am running it against the seed today. Can you review S1-10 (Login, 07, 08) once I flag it? You know the error codes best.
- to Javeria: thanks for rewriting `sample_responses.json` and for the 422 plus `attempts_left` on OTP, that is exactly what screen 05 needs. I will use the outbox for the codes. If your reset endpoints exist I wire them today, otherwise I say so.
- to Qurat ul Ain: the seed is what I log in with, thank you. Your lab test is this afternoon, so no asks from me. The `/teacher/*` placeholder stays until you swap it in.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Finished the S1-12 models and the seed (two academies, 8 plus 2 students, one ended and one upcoming enrollment) and got S1-13 working: `/api/tutor/schedule`, `/api/tutor/sessions/{id}` and `/api/tutor/dashboard`, 95 tests green at the time. I had not tested the idle timeout or cancelled/inactive cases, and my mocks still had the wrong week.
**Today (50% capacity, lab test this afternoon):** Light day. Edge cases for S1-13 (cancelled sessions, inactive class, idle timeout through the tutor routes), then it goes to In Review. After that the PO review of everything delivered so far against my acceptance criteria, and regenerating the mocks from real API output for the week of Mon 2 Nov. S1-14 only if there is time, and I doubt there will be.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: please review `app/teacher_api.py` and `tests/test_teacher_api.py` when you can (it will be In Review by lunchtime). Two decisions I want you to check: sessions of an inactive class vanish from the schedule and counts but the detail still opens, and I rely on your `get_current_user` for the idle timeout, so I only test it, I do not re-implement it. Also still need your OK on my three lines in `main.py`.
- to Javeria: thanks, and you are right to keep S1-05/06 In Review until someone looks. I will not accept them as PO until they have been run through a real uvicorn call, which is your plan anyway. I have run the whole suite twice today and the flaky invites test did not show up.
- to Maneeha: the mocks in `src/teacher/mocks/` are regenerated from the real API (week 2-8 Nov, error shape is now `{error:{code,message}}` like the real one). Detail has one new field, `class_active`. Cancelled sessions come with `status: "cancelled"`, so please keep that state in mind for the week grid. I am not touching your folders.

### Impediments raised (Scrum Master's list)
- None
