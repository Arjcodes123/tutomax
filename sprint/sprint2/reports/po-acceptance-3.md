# Sprint 2: Product Owner acceptance pass 3 (Day 8, Sat 5 Dec 2026, round 1), by Qurat ul Ain

Update to `po-acceptance-1.md` and `po-acceptance-2.md`; whatever is not listed here stands as written there. Same rule: a story is accepted only after a second person has run it and written it down. The only new second-person runs since pass 2 are the ones in Maneeha's Day 7 worklog, so this pass decides S2-11 and S2-12 and nothing else. Everything I built today has only my own runs and stays "In Review" until a second person writes a run (round 2).

## Verdicts
| Story | Pts | Verdict | Basis, and what is not covered |
|---|---|---|---|
| S2-11 student dashboard | 8 | **Accepted in reduced scope** | Maneeha's written run (Day 7 worklog, "Second-person run: S2-11"): keys as in contract 19; history, present, absent and whole percent equal her own counts from the raw rows; upcoming 14 days and nothing after an end date; amount due equals the database and `/api/me/invoices`; latest grade; a student sees only their own rows (ids in the address, another academy); admin, tutor, parent, Platform Admin 403, no session 401; page checked at 360 and 1280 px against the API, screenshot looked at. She found no defect. The written criterion "a student sees only their own attendance and classes" is met. **Not covered:** a parent view (S2-17), choosing a term (history is grouped under term headings instead), a pending account (not tried), a real phone, a very long history. The student grades list I added today (below) is my own work and is not part of this acceptance |
| S2-12 reports | 13 | **Accepted in reduced scope** | Maneeha's written run (Day 7 worklog, "Second-person run: S2-12 report pages"): form checks of screen 27, attendance (screen 28) and revenue (screen 30) for academy, class and student over four periods, every title and cell equal to her own numbers; the CSV equals the API reply, has the byte order mark and opens in Excel with right columns, accented and Urdu names unharmed (F1 confirmed fixed); empty period shows screen 31; other academies' ids refused; tutor and student Access denied. Criteria met: numbers match the attendance rows, an empty range shows screen 31, the CSV opens in Excel. **Not delivered:** PDF export, the grade trends report (screen 29), the charts of 28 and 30. **Open remark F3:** the result page does not say which class or student was chosen |

## Not accepted yet (my own work of today, no second person yet)
| Story | Pts | State | What a second person must run |
|---|---|---|---|
| S2-18 grades | 11 | Built today, **In Review** | Terms page (create, edit, overlaps refused); tutor grade entry with the 0 to 100 check and the screen 39 message; tutor history (own classes only); admin grade history; student grades page. Tests I ran: 9 backend and 12 frontend tests of my own plus the older terms, grade and history tests (96 backend passed). No browser walk on a real server yet, so no claim on layout at 360 / 768 / 1280 px |
| S2-09 classes and enrollment | 15 | Remaining parts built today, **In Review** | Screen 21 student detail; enrollment filters (name, class, status); the cross-academy decision (contract 12.5): "leave" then a new invitation to another email |
| S2-16, S2-20, S2-23 | 8, 5, 7 | Unchanged from pass 2 | Not mine to run today |

## Totals as of this note
Accepted **14 stories, 102 of 188** points (81 in pass 2, plus 8 and 13). Not accepted 46 (S2-09 15, S2-16 8, S2-18 11, S2-20 5, S2-23 7). Not up for review 14 (S2-24 8, S2-26 6). Earlier cut 26 (S2-13, 17, 21, 22, 25), now reinstated by the owner; each owner reports their own state and none of them is counted here. 102 + 46 + 14 + 26 = 188.

## Sprint-level criteria
| # | Criterion | Today |
|---|---|---|
| 5 | Class, tutor, schedule, invite and enroll a student | Maneeha's walk from an empty database passes 56 of 57 and 58 of 58 (the one miss is her own layout rule, said in her log); met |
| 6 | Student sees attendance and upcoming classes | Met: Maneeha's run of `/home` on the real API |
| 7 | Attendance report with CSV download | Met: Maneeha's run, Excel check |
| 8 | Installable PWA | Not met in my knowledge: reinstated, Maneeha reports it |
