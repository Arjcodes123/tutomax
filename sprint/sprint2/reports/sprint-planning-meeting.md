# Sprint 2 Planning (Thu 26 Nov 2026)

Scribe's record, compiled from each member's Day 1 planning notes (`sprint/sprint2/standups/day01/`).

## Attendees
Abdul Rehman Javaid (Scrum Master), Javeria, Maneeha, Qurat ul Ain (Product Owner).

## Inputs
- Lecturer's feedback: a teacher sign-up form was expected, and every teacher must give a LinkedIn profile.
- Change Request CR-01 and SRS v1.1.
- Team rule: **everything left in the product backlog is Sprint 2.**

## Sprint goal
Finish the product described in SRS v1.1: a new academy can be set up with no seed data, tutors join by sign-up or
invitation, the admin runs classes and fees, students and parents see their data and pay in test mode, and
notifications, reports, the audit trail and deployment are in place.

## Scope and capacity
26 stories, 179 points, 8 working days (Thu 26 Nov to Sat 5 Dec). That is 22.4 points a day against 9.8 in Sprint 1,
about 2.3 times. All four members raised this as their main concern. Agreed handling:
1. Work in the order S2-03 to S2-10, then payments, grades, dashboards and reports, then the rest.
2. Nothing is marked Done without a second person's written run.
3. The burndown is reviewed honestly at the Day 4 check-in. Nothing is removed from the sprint before then.

## Planning poker: proposed estimate changes (NOT yet agreed; draft points stand)
| Story | Draft (share) | Proposed | By | Reason |
|---|---|---|---|---|
| S2-09 | ARJ 7 | 9 | Abdul Rehman Javaid | Transfer to another academy does not fit "one email, one academy" and needs a design |
| S2-09 | Qurat ul Ain 6 | 8 | Qurat ul Ain | Many screens; transfer needs a design |
| S2-19 | Javeria 8 | 10 | Javeria | Scheduler, retries, delivery status, undecided second channel |
| S2-20 | Javeria 5 | 3 for code | Javeria | Adapter exists; still not Done without a real inbox |
| S2-23 | ARJ 3 | 5 | Abdul Rehman Javaid | Stored lockouts and academy time zone are each real work |
| S2-24 | Maneeha 3 | 5 | Maneeha | Playwright is new to the repository; real phone check |
| S2-26 | Qurat ul Ain 2 | 3 | Qurat ul Ain | Manual, test cases and results |

To settle at the Day 2 scrum.

## Product Owner decisions
- Onboarding an academy asks for the first admin's name and email.
- A new sign-up replaces an unverified one; verified, active and invited accounts are never replaced. Javeria agrees,
  on condition that old codes and reset links die with the replaced sign-up.
- Admin dashboard figures: academy name, active classes, enrolled students, pending join requests.

## Questions for the lecturer (open)
1. Is an installable PWA shell without offline data enough?
2. Which test-mode payment gateway is acceptable, and is a fake gateway enough without sandbox keys?
3. Second notification channel (FR-6.4): does in-app count, or must it be a messaging service?
4. Grades: what score range, and what is a "term"?
5. Transfer to another academy when one email is one account: is a new linked account acceptable?
6. Must the demo be deployed on HTTPS and send real email?
7. LinkedIn: is a format check enough, and may tutors from before CR-01 stay without a profile?

## Needed from outside the code
Brevo account and verified sender, payment sandbox keys, a second message channel, hosting, a real phone.

## Planning poker outcome (settled Fri 27 Nov, Day 2, by the Scrum Master)
Settled in writing before the others' Day 2 work, from each person's own reasons on Day 1. A teammate who disagrees
says so at the next scrum.

| Story | Share | Outcome | Reason |
|---|---|---|---|
| S2-09 | Qurat ul Ain 6 -> 8 | Agreed | Under the Day 2 split she builds classes, subjects, schedule and the screens 12 to 21, including those for enrollment |
| S2-09 | Abdul Rehman Javaid 7, proposed 9 | Not changed | The screens moved to Qurat ul Ain, and the in-academy API fitted the estimate. Cross-academy transfer is only a design until lecturer question 5 is answered; a membership model would be a new estimate |
| S2-19 | Javeria 8 -> 10 | Agreed | Scheduler, retries, delivery status and a second channel are four separate pieces |
| S2-20 | Javeria 5, proposed 3 for code | Not changed | The story includes a real email in a real inbox. 3 points of code may be burnt down; 2 stay until that is shown |
| S2-23 | Abdul Rehman Javaid 3 -> 5 | Agreed | Stored lockouts and an academy time zone are each real work |
| S2-24 | Maneeha 3 -> 5 | Agreed | Playwright is new to the repository, and the phone check is on top |
| S2-26 | Qurat ul Ain 2 -> 3 | Agreed | Manual, test cases and test results |

Computed by script: **179 -> 188 points** (+9). Per person: Abdul Rehman Javaid 56, Javeria 51, Maneeha 43, Qurat ul Ain 38. That is 23.5 points a day against 9.8 in Sprint 1
(2.4 times), so the capacity concern is now bigger, not smaller. The Day 1 burndown figure (163) was recorded
against 179; the 9 added points are a Day 2 scope-estimate change, not lost work.
