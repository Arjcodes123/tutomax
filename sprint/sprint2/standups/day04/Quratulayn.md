## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**PO answers (so Javeria can build, and others are not waiting):**
1. **Replaced fee (Javeria's Day 3 ask 2): yes, as I narrowed it on Day 3 and wrote in contract 13.3.** A fee is skipped for a period only when the student's invoice for that period comes from a deactivated fee of the same class and cycle that was created before the replacement. Two fees side by side are both charged. Build generation on that text.
2. **P1 remainder: yes** (409 with the generic `email_exists` text when the open invitation elsewhere is an Academy Admin one). Same answer as Day 3, Javeria's file.
3. **S2-04: accepted** (already said Day 3; Abdul Rehman Javaid set it Done). **S2-07: not accepted yet in this standup**, I run Maneeha's page today and decide in my worklog.
4. **Terms:** I own the page that creates terms, with the grade pages. Seed terms go into `seed.py` today.

**Yesterday:** S2-09 classes pages, subjects and schedule APIs, PO decisions 1 to 6, second-person run of S2-02 (accepted), contract v0.12. 645 backend and 200 frontend tests passed.
**Today:** (1) Pages for tutor subjects and the weekly schedule (screens 14, 15). (2) Enrollment pages: list, enroll with the mid-term note, transfer (17 to 20). (3) Seed terms. (4) My second-person run of Maneeha's S2-07 page in a browser, and the acceptance decision. (5) Grade API (S2-18) only if time is left; I expect none.
**Blockers:** None.
**Replies to the team:**
- to Javeria: the replaced-fee rule is yes (above), and generation is final in 13.3. I saw nothing of yours that needs a PO answer apart from the P1 remainder, which is yes.
- to Abdul Rehman Javaid: thank you for the run of my subjects and schedule APIs. My enrollment pages are built today, so I run your enrollment API (12.4) through them, including a transfer, and write it down. Cut order in your check-in: I decide it at tomorrow's scrum; my proposal is in my worklog. The terms page and seed terms are mine (seed done today).
- to Maneeha: I run your join requests page today (you asked for it). Thank you for the classes run; if you find anything in screen 12, 13 or 16, tell me in your worklog. I added a Schedule link on each active class card and a "Tutors and subjects" link above the list in `ClassList.tsx`; in `AdminPortal.tsx` I only added my routes and `enrollment` to the filter (the Invitations route is yours, I left it).
