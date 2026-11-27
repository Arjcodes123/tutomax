# Mid-sprint check-in, Day 5 (Mon 9 Nov 2026), by Abdul Rehman Javaid (Scrum Master)

Written at the start of Day 5, from the Day 4 worklogs, the state files and the code as it stands this morning.

## Where we are
- Scope is 103 points (80 plus S1-16 to S1-19 added on Day 4). The ideal burndown for today is 51.5.
- The recorded burndown says 23 left after Day 4. That figure has two problems.
  1. S1-09 (5 points) is in nobody's state file, so the compile script counts it as open. It was delivered on Day 1, accepted by the PO on Day 3 and retested against the real backend on Day 4. Real work left is 18, not 23. Maneeha adds it to her state file.
  2. In Review stories show 0 points remaining, but the Definition of Done needs a teammate to have run the story. By that rule 36 points are Done (S1-01, 02, 03, 04, 08, 12, and S1-10 which Abdul Rehman Javaid approved in writing on Day 4) and 67 are not.
- Work-left view: 18. Done-by-DoD view: 67 left. The gap is the review queue, nothing else. The second number is the one the Sprint Review will be judged on.

| Story | Owner | State | What is missing |
|---|---|---|---|
| S1-05, 06 | Javeria | In Review | Abdul Rehman Javaid findings 2, 3, 5, 6 fixed on Day 4; needs a re-run by a second person |
| S1-07 | Javeria | In Review | Not reviewed by anyone yet (Abdul Rehman Javaid today) |
| S1-10 | Maneeha | Approved by Abdul Rehman Javaid | Mark Done |
| S1-11 | Maneeha | In Review | Abdul Rehman Javaid review today and tomorrow |
| S1-13 | Qurat ul Ain | In Review | Three 500 inputs fixed in code (checked, all 422); tests for them still to add |
| S1-14 | Qurat ul Ain | In Review | Needs a review against screens 33, 34, 41 (Maneeha) |
| S1-16 | Javeria | In Progress | Hookups landed; tests for reset revocation and per-IP limits, contract text |
| S1-17 | Qurat ul Ain | To Do | Nothing started, 8 points |
| S1-18 | Maneeha | In Progress | 36 Vitest tests done; keyboard pass, contrast, mobile pass left |
| S1-19 | Abdul Rehman Javaid | In Review | Nobody else has run `dev.cmd` yet |

## Risks
1. Review bottleneck (high). 8 stories wait for a second person, and Abdul Rehman Javaid is at 50% on Day 7. Mitigation: one written review per person per day before new code. Suggested pairs: Abdul Rehman Javaid reviews S1-07, S1-11, S1-16; Maneeha reviews S1-14 and how the UI uses S1-13; Javeria reviews S1-13 and S1-19 (runs `dev.cmd`); Qurat ul Ain reviews S1-18 and accepts S1-10 and S1-11 as PO.
2. S1-17 is untouched (high). 8 points: model or columns, API, UI, tests, all after S1-13 and S1-14 close. Cut line: if the attendance API and its tests are not finished by end of Day 7, the UI moves to Sprint 2 and we say so openly at the review.
3. Demo date (medium). The server clock decides "today" on the dashboard and the seed is relative to a date. Qurat ul Ain picks a demo-date seed before Day 9. Demo with the seeded tutor Sana, not a freshly invited one.
4. Shared dev database (medium). `tutomax.db` gained a column on Day 4. An old copy is now refused at startup with a clear message, but each person must run `dev.cmd -Reset`. Unknown for the people who have not yet.
5. Per-IP limits and the demo (low to medium). Behind the Vite proxy every request has the same IP, so "10 forgot-password requests per hour" is shared by everybody in the room. `dev.cmd -NoIpLimits` exists for rehearsals; the demo itself runs with the limits on.
6. Not covered at all so far: a real phone, a screen reader, colour contrast with a tool, truly parallel requests. We say so in the review instead of hiding it.

## Decisions
- Add nothing to scope. The extra capacity goes to review, because that is where the points are stuck (Pacing rule).
- A story is Done only after a second person has run it and written a line about it in their worklog. State files use "In Review" until then.
- S1-17 cut line as above (end of Day 7), the PO decides.
- Alembic stays out of Sprint 1 (S1-19 uses a documented reset script and a startup stale-schema check). It is a Sprint 2 planning item together with the PostgreSQL move.
- Bookkeeping: S1-09 goes into Maneeha's state file. The Day 5 burndown is compiled after everybody's state files are updated.
- Javeria's item 7 (409 `email_exists` across academies) stays with the PO. Abdul Rehman Javaid's proposal: keep the 409 with a generic message and write the trade-off in the contract.

## Plan to the review (Sat 14 Nov)
Day 5-6: reviews, S1-16 closed, S1-17 API. Day 7 (Abdul Rehman Javaid at 50%): S1-17 cut decision, S1-18 finished. Day 8: UI integration and README. Day 9: integration day, everybody tests everybody's work, code freeze in the evening. Day 10: morning fixes only, demo in the afternoon.
