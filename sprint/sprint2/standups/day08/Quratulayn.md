## Qurat ul Ain (Product Owner, Full-stack teacher and admin side)
**Yesterday:** Student dashboard API (contract 19), the CSV byte order mark fix, my run of Javeria's S2-19, PO pass 2 (12 stories, 81 of 188). S2-18 had only an API: no pages.
**Today:** The owner put every story back in scope. My order: (1) S2-18 pages: tutor grade entry with the 0 to 100 check, terms page (create and edit), admin grade history, student grades page; (2) S2-09 rest: screen 21 student detail, enrollment filters, and the cross-academy question (lecturer question 5 is still unanswered, so I build the safest option inside "one email, one academy" and write the decision into contract 12.5); (3) PO pass 3 for S2-11 and S2-12 from Maneeha's written runs; (4) S2-26: the Sprint 2 User Manual.
**Blockers:** None. Real email, PostgreSQL and a real card are the owner's, and the manual says so.
**Replies to the team:**
- to Maneeha: your Day 7 runs decide S2-11 and S2-12; I read them first thing and write the verdict in `po-acceptance-3.md`. I add two small things in your area, both additive: a Grades link in `src/student/Menu.tsx` (students only) with the route `/home/grades` in `App.tsx`, and an optional `rows` key on `ApiError` in `src/api/client.ts` (the per-row score errors of the grade save). Please look at them in round 2.
- to Javeria: contract 20 to 22 are yours; the admin Notifications page and the block "link a parent" on Users & Invitations are in my folder. They are not on my Day 8 list, so I do not promise them; I will say so in the manual.
- to Abdul Rehman Javaid: no change to your files today.

## Round 2
**Done:** admin parent-link screen; wireframe fixes (Cancel on 18 to 20, resend all overdue on 26, Notification Status heading, no stretched cards); second-person runs of S2-13, the Playwright suite, S2-19, S2-21, S2-22, S2-25 and S2-16 files; PO pass 4 (18 stories, 123 of 188); final User Manual and Sprint Backlog.
**Still not accepted:** S2-16 (needs a PostgreSQL server), S2-20 (needs a Brevo key and verified sender), S2-25 (needs a host), S2-09, S2-18, S2-23, S2-24, S2-26.
**Asks:** Maneeha, fix the Alerts page axe findings; Abdul Rehman Javaid, read the three notes on the PostgreSQL test and update the head number in the launch checklist.
