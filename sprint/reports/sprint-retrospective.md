# Sprint 1 Retrospective, transcript (Sat 14 Nov 2026, late afternoon, team only)

Scribe notes. Present: Abdul Rehman Javaid (Scrum Master, facilitates), Javeria, Maneeha, Qurat ul Ain (PO). The lecturer has left. Format: Went well / To improve / Actions, then a vote.
Built only from the four "Retrospective input" sections written by the team on Day 10. Nothing was added from outside those inputs, except the numbers table at the end,
which is taken from `burndown.md`, `po-acceptance-final.md`, `integration-report-day09.md` and the Day 10 worklogs.

Ground rules (Abdul Rehman Javaid): we talk about the process, not about people. Everyone says one thing at a time. Phones down. Chai is allowed.

---

## 1. Check-in

**Abdul Rehman Javaid:** Okay, retro. First, one word each for how Sprint 1 felt. I start: "tiring, but honest".

**Javeria:** "Sticky." Because of the cookie.

**Maneeha:** "Green." Because the tests were green every day after Day 5.

**Qurat ul Ain:** "Strict". I know, I know, I was the strict one.

**Abdul Rehman Javaid:** Good. The three of you wrote your inputs already, I read them all. I will put them on the wall by topic and we will see what repeats.

---

## 2. What went well

**Abdul Rehman Javaid:** I will read what each of us wrote and we group them. Mine first. The rule "a second person ran it and wrote it down" made acceptance real: 69 points on Day 7, 90 on Day 9, 98 this morning, and nobody argued about the number.

**Qurat ul Ain:** Mine is the same rule. It felt slow and annoying on Day 7, but it moved people. S1-11, S1-14, S1-17 and S1-18 all got their lines because I wrote down exactly what I needed. The number went 69, 90, 98 and I never bent the rule.

**Javeria:** Mine too, nearly the same. "Annoying but honest." It showed 69 accepted on Day 7, not what the board suggested.

**Maneeha:** Same. I said "harsh on Day 7", and now I trust the number because I can quote the sign-off. My own states only moved after I had one.

**Abdul Rehman Javaid:** Four out of four. Group one: **the second-person rule**. Putting it on the wall with four stickers.

**Maneeha:** Group two? Mine was review findings becoming tracked work. Javeria's and Qurat ul Ain's reviews of my pages found real things: an invite text naming a screen that does not exist, a 19 px link, focus after submit. Each one was fixed or written down with a reason.

**Qurat ul Ain:** I wrote the same from my side. Javeria's and Abdul Rehman Javaid's reviews found the concurrent invite 500, the OTP responses and the session revocation gap, and Maneeha's Chrome review found the 19 px link and the focus issue. And the test counts, 209 and 65, grew with the findings.

**Javeria:** Mine: every bug found in review got a test. And the cross-area findings were polite and quick, my `client.ts` notes to Maneeha, her invite text fix.

**Abdul Rehman Javaid:** Mine is close: publishing the API contract on Day 1 let Maneeha and Javeria build against it from Day 2, and review findings were written down instead of fixed silently. Group two: **reviews and written findings**, four stickers.

**Javeria:** Group three, we wrote limitations down early. README section 8, my Day 7 notes, the integration report. Nobody was surprised on Friday.

**Abdul Rehman Javaid:** I add the rehearsals on a clean copy: they found the missing install step in the README and the wrong 409 in the checklist, things tests would never find.

**Javeria:** Ha, the 409. We both believed it.

**Maneeha:** Group four is private ports and private scratch DBs for real-browser runs. Nobody lost a database. Abdul Rehman Javaid wrote the same: private ports, DB and outbox per person plus `dev.cmd -Reset` ended the stale `tutomax.db` mess of Day 3.

**Abdul Rehman Javaid:** Yes. Group four: **private ports and DB**. And Qurat ul Ain, your last one?

**Qurat ul Ain:** Saying no to scope on Day 4. I wrote the refused list: grades, other dashboards, PWA, payments. I added only hardening and one SRS feature. Nobody lost a week to half-built Sprint 2 things.

**Maneeha:** I admit I wanted to do the PWA early.

**Qurat ul Ain:** I know. Thank you for listening.

| Went well | Who wrote it | Stickers |
|---|---|---|
| Second-person rule made acceptance honest (69 to 90 to 98) | Abdul Rehman Javaid, Javeria, Maneeha, Qurat ul Ain | 4 |
| Reviews found real bugs, findings became tracked work, tests grew | Abdul Rehman Javaid, Javeria, Maneeha, Qurat ul Ain | 4 |
| Limitations written down early, clean-copy rehearsals found real things | Javeria, Abdul Rehman Javaid | 2 |
| Private ports, DBs and scratch folders for browser runs | Abdul Rehman Javaid, Maneeha | 2 |
| Saying no to scope on Day 4 | Qurat ul Ain | 1 |

---

## 3. What to improve

**Abdul Rehman Javaid:** Now the harder wall. I will not read it all, let us just find what repeats. Who has the cookie?

**Javeria:** Me, first item. The auth cookie belongs to the host, not the port, and every dev backend uses the same dev key. On Day 3 and again on Day 9 somebody's login or logout killed another person's session. On Day 9 my Sign out never even reached my API.

**Maneeha:** Mine is first item too. It cost me, Abdul Rehman Javaid twice, and Javeria time on Days 8 and 9.

**Abdul Rehman Javaid:** And mine, second item. I found it late and only documented it, which was the cheap way out. Qurat ul Ain?

**Qurat ul Ain:** Third item in my list: shared `localhost` cookie, shared dev key, colliding ports and scratch folders, and `d9/outbox`.

**Javeria:** The `d9/outbox` thing, I read Maneeha's mail by accident.

**Maneeha:** And I read yours. We both called it `d9`.

**Abdul Rehman Javaid:** So: **cookie, ports, scratch names**, four out of four again. Next. Who wrote about reviews being late?

**Javeria:** Me. From Day 3 to Day 5 about eight stories sat In Review and too few people were reviewing. I was part of it, I wrote my own stories fast and my reviews slowly. The "one written review per day" rule came after the problem.

**Qurat ul Ain:** Mine is the same on acceptance. I was the bottleneck, and I had a conflict: my own story, my own acceptance. I did the big passes on Day 7 and Day 9 instead of story by story, so evidence came late. I also closed my Day 9 report before your Day 9 notes existed.

**Abdul Rehman Javaid:** I wrote the same thing from the other side. Second-person evidence came on the last two days, so S1-15 and S1-17 hung In Review. And I clicked the Swagger buttons only today, although Javeria asked on Day 8, and I never got a second person to follow the README.

**Maneeha:** Mine: S1-15 and S1-17 sat open because the second person's line came late, not because code was missing. We waited for each other on Days 8 and 9.

**Abdul Rehman Javaid:** Four again. **Late evidence, review bottleneck.** Next, estimates.

**Qurat ul Ain:** Mine, second item. First estimates were too generous, we were far ahead on Day 1, backlog nearly empty, then Day 3 went up from 31 to 42 because of the stale database and port clashes. I added 23 points on Day 4 by guesswork. And my Sprint 2 list is guesses until the team estimates it.

**Abdul Rehman Javaid:** I wrote it too, first item. We were far ahead of the ideal line from Day 1 and I only added a pacing rule on Day 2 instead of re-planning with the PO.

**Javeria:** Mine is combined with the burndown miscount. On Day 5 the board said 23 points left against an ideal of 51, but S1-09 was missing from Maneeha's state file and In Review counted as zero remaining, so the true number was somewhere between 18 and 67.

**Maneeha:** Sorry, the S1-09 was mine.

**Abdul Rehman Javaid:** It happens, and the check-in found it. We did not hide it. Now the last topics, which are single stickers. Maneeha.

**Maneeha:** I parked Javeria's `client.ts` findings: global `account_disabled` handling, 422 text on `/teacher/sessions/abc`, fetch timeout, Retry-After fallback. The reason was honest, shared code, and I could not re-verify in a browser before the freeze. But a disabled user in an open session can still see odd errors. And I never clicked the auth pages at 360 px.

**Javeria:** It was the right call. I would have said the same.

**Qurat ul Ain:** My third item is also about our test environment: no real phone, no screen reader, no Playwright, and window resize does not work, so too much of "verified" means "verified in an iframe by someone in their own tab".

**Maneeha:** Mine too, third item.

| To improve | Who wrote it | Stickers |
|---|---|---|
| Shared `localhost` cookie, one dev key, colliding ports and scratch folders | Abdul Rehman Javaid, Javeria, Maneeha, Qurat ul Ain | 4 |
| Second-person evidence late, review bottleneck, PO acceptance in big passes | Abdul Rehman Javaid, Javeria, Maneeha, Qurat ul Ain | 4 |
| Estimates too generous, burndown miscount (S1-09, In Review as zero) | Abdul Rehman Javaid, Javeria, Qurat ul Ain | 3 |
| Parked `client.ts` findings, auth pages not clicked at 360 px | Maneeha | 1 |
| Test environment limits (no phone, no screen reader, no Playwright, iframes) | Maneeha, Qurat ul Ain | 2 |
| S1-15 not closed early: Swagger buttons late, README never followed by a second person | Abdul Rehman Javaid | 1 |

---

## 4. Candidate actions

**Abdul Rehman Javaid:** Now actions. I collected the proposals from our inputs. Eight, I merged the ones that were the same. Let me read them and the owner each of you wrote.

1. **Second-person run column and named reviewer from day one.** A "second-person run" column on the board, the reviewer named at planning (and for the PO's own stories not chosen by her at the end), the PO accepts each story the same week it is built, no big pass in the last two days, only the PO's accept moves it to Done. Proposed by all four. Javeria adds: a check in `compile_day.py` that fails when a backlog story is missing from every state file and counts In Review as not done. Owners: Abdul Rehman Javaid keeps the board and the script, Qurat ul Ain the accept note.
2. **Estimate from our measured pace.** Planning Poker, plan about 60 to 70 accepted points (we accepted about 90 in 10 days but part of it was hardening and review work). Commit about 70, write the cut line before starting. Owners: Qurat ul Ain for the estimating rule, whole team on planning day. Qurat ul Ain adds: ask the lecturer the four open questions in week 1 (PWA offline, payment gateway for test mode, second notification channel, CSV or PDF), not in week 3.
3. **Own port block and own names.** One block per person (Javeria's is 8013 / 5273), scratch folders with the person's name, `127.0.0.1` for a second backend, written in the README and the checklist. Plus the root fix: Abdul Rehman Javaid fixes the cookie clash with a cookie name or dev secret per run. Success check from Javeria: first Sprint 2 week has no cross-logouts.
4. **The `client.ts` small story** (Maneeha, first week): `account_disabled` mid-session, readable 422 text, fetch timeout, Retry-After fallback, with tests, and the 360 px click-through of the auth pages in its Definition of Done.
5. **PostgreSQL with Alembic as a real, estimated story** (Abdul Rehman Javaid), so the database is not "never run" again.

**Qurat ul Ain:** Is it five? You said eight.

**Abdul Rehman Javaid:** After merging, five. I counted wrongly before the chai. Good catch.

**Javeria:** Where is the Swagger one? I mean the close-out of S1-15.

**Abdul Rehman Javaid:** It is done today. The rest of it, the README followed by someone other than me, is in Qurat ul Ain's order as item 1 of Sprint 2, 2 points. It is not an action, it is a story.

---

## 5. Voting

**Abdul Rehman Javaid:** Each person has three dots. You can put more than one on the same action. Top three go to Sprint 2 planning as team commitments. Eyes closed, no peeking at Javeria's dots.

**Javeria:** I am not peeking, they are already on the wall.

*Result, counted by the scribe.*

| # | Action | Abdul Rehman Javaid | Javeria | Maneeha | Qurat ul Ain | Total |
|---|---|---|---|---|---|---|
| 1 | Second-person run column, named reviewer, accept per story | 1 | 1 | 1 | 1 | 4 |
| 2 | Cookie and ports: root fix plus personal port blocks and names | 1 | 1 | 1 | 0 | 3 |
| 3 | Estimate with measured pace, commit about 70, cut line first | 0 | 1 | 0 | 2 | 3 |
| 4 | `client.ts` small story with 360 px click-through in its DoD | 0 | 0 | 1 | 0 | 1 |
| 5 | PostgreSQL with Alembic as an estimated story | 1 | 0 | 0 | 0 | 1 |

(12 dots in total, 4 people times 3.)

**Maneeha:** Mine only has one dot. I feel sad.

**Abdul Rehman Javaid:** It is not sad, it is first in your list and it is already item 2 in the PO's recommended order for Sprint 2. It just does not need a team commitment.

**Qurat ul Ain:** Same for the PostgreSQL one, it is item 3 in the order. It is a story, not a process change. The vote is about how we work.

**Abdul Rehman Javaid:** Agreed. So the top three, and what happens next:

### Top 3 actions for Sprint 2 (team commitments)

| Rank | Action | Owner | How we know it worked |
|---|---|---|---|
| 1 | "Second-person run" column on the board, reviewer named on the first day of every story, the PO accepts the same week, `compile_day.py` check for missing stories and In Review counted as not done | Abdul Rehman Javaid (board and script), Qurat ul Ain (accept note), everyone follows | Nothing sits In Review at the end; no big acceptance pass on the last two days |
| 2 | Cookie clash fixed at its root (cookie name or dev secret per run), personal port blocks and name-tagged scratch folders in the README and the checklist | Abdul Rehman Javaid writes it, everyone follows | The first Sprint 2 week has no cross-logouts |
| 3 | Estimate with Planning Poker from our measured pace, commit about 70 points with a written cut line, lecturer's four open questions asked in week 1 | Qurat ul Ain (rule), whole team | Plan is not exceeded by day 3 and no 5-point story is done in an hour |

**Javeria:** The "5-point story in an hour" is a bit harsh.

**Qurat ul Ain:** It is a joke and also true. The estimates were generous.

**Abdul Rehman Javaid:** Not top three, but they stay in the Sprint 2 list as stories: the `client.ts` items (Maneeha, with the 360 px click-through of the auth pages in the Definition of Done) and PostgreSQL with Alembic (Abdul Rehman Javaid).

---

## 6. Closing

**Abdul Rehman Javaid:** Appreciation round, short. Mine first: Qurat ul Ain, thank you for never bending the number. Javeria, your line per checklist part is what S1-15 needed. Maneeha, thank you for parking the findings instead of risking the freeze.

**Javeria:** Abdul Rehman Javaid, thank you for taking the Swagger clicks off my list, and for reading my contract edits so fast. Maneeha, sorry for reading your mails.

**Maneeha:** Javeria, your review notes were polite, I never felt bad. Qurat ul Ain, thank you for writing exactly which line you needed.

**Qurat ul Ain:** Everyone, thank you for the lines. I know they were annoying to write.

**Abdul Rehman Javaid:** Retro closed. Tomorrow is Sprint 2 planning, which is not part of this run. Start from section E of the candidates file.

**Maneeha:** One more chai first.

*End of Retrospective.*

---

## Sprint 1 in numbers

All values are taken from the project files. Nothing here was computed from memory.

| Item | Value | Source |
|---|---|---|
| Working days | 10 (Tue 3 Nov to Sat 14 Nov 2026) | PROTOCOL.md |
| Team | 4 students | PROTOCOL.md |
| Scope at start | 80 points (S1-01 to S1-15) | burndown.md notes |
| Scope change | +23 points on Day 4 (stretch stories S1-16 to S1-19) | burndown.md notes |
| Final scope | 103 points, 19 stories | po-acceptance-final.md |
| Accepted by the PO | 69 (Day 7), 90 (Day 9), 98 (Day 10 morning), 103 (after S1-15 was set Done and accepted) | burndown.md, po-acceptance-final.md |
| Original 80 points | all accepted | review, S1-15 accepted |
| Stretch 23 points (S1-16 to S1-19) | all accepted | po-acceptance-final.md |
| Sprint Goal | MET (PO decision) | po-acceptance-final.md |
| Backend tests | 209 passed (pytest) | integration-report-day09.md, Day 10 worklogs |
| Frontend tests | 65 passed (Vitest, 3 files) | integration-report-day09.md, Day 10 worklogs |
| Frontend build | passes, 51 modules | integration-report-day09.md |
| Planning number proposed for Sprint 2 | 60 to 70 points per 10 working days, commit about 70 | sprint2-candidates.md |

### Burndown (story points remaining, from `burndown.md`)

| Day | Date | Ideal | Actual |
|---|---|---|---|
| 0 | start | 103.0 | 103 |
| 1 | Tue 3 Nov | 92.7 | 61 |
| 2 | Wed 4 Nov | 82.4 | 31 |
| 3 | Thu 5 Nov | 72.1 | 42 |
| 4 | Fri 6 Nov | 61.8 | 23 |
| 5 | Mon 9 Nov | 51.5 | 15 |
| 6 | Tue 10 Nov | 41.2 | 4 |
| 7 | Wed 11 Nov | 30.9 | 3 |
| 8 | Thu 12 Nov | 20.6 | 2 |
| 9 | Fri 13 Nov | 10.3 | 2 |
| 10 | Sat 14 Nov | 0.0 | 0 |

Notes from `burndown.md`: scope was 80 points until Day 4; Days 1 to 3 are counted against 103 for simplicity, which is why Day 3 rises from 31 to 42. A story counts as burned down when its owner sets it In Review or Done, which is weaker than "accepted by the PO".
