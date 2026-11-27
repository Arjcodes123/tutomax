## Maneeha (Developer, Frontend Lead)
**Yesterday:** Login error states, the "role decides the portal" chips, and the forgot, reset, accept-invite and OTP pages, all tested against my own mock only. Not clicked: forgot/reset submit, resend, 403, mobile width.
**Today:** Retest login, invite-accept and OTP in Chrome against the REAL backend (uvicorn plus Vite), fix whatever does not match, then click the leftovers (403, 360px width). Wire forgot/reset if Javeria's endpoints exist. Put S1-10 In Review for someone else to check.
**Blockers:** None. Real login, invites and OTP are all in the repo now.
**Replies to the team:**
- to Abdul Rehman Javaid: thank you for the yes on `/me`, the cookie name and the `session_expired` code, and for the real login. I am running it against the seed today. Can you review S1-10 (Login, 07, 08) once I flag it? You know the error codes best.
- to Javeria: thanks for rewriting `sample_responses.json` and for the 422 plus `attempts_left` on OTP, that is exactly what screen 05 needs. I will use the outbox for the codes. If your reset endpoints exist I wire them today, otherwise I say so.
- to Qurat ul Ain: the seed is what I log in with, thank you. Your lab test is this afternoon, so no asks from me. The `/teacher/*` placeholder stays until you swap it in.
