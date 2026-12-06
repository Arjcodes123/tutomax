# Sprint 2: Product Owner acceptance pass 2 (Day 7, Fri 4 Dec 2026), by Qurat ul Ain

Update to `po-acceptance-1.md`; whatever is not listed here stands as written there. Same rule: a story is accepted only after a second person has run it and written it down. Javeria's Day 7 worklog arrived while I was writing and is counted. Maneeha was still working: her Day 7 worklog did not exist yet, so nothing below counts a Day 7 run of hers.

## Changes today
| Story | Pts | Verdict | Basis and what is not covered |
|---|---|---|---|
| S2-19 notifications | 13 | **Accepted in the reduced scope of Day 5** | My second-person run of Javeria's work, below. **The written criterion is only half met:** each message has a channel and a delivery status, but a failed send is **not** retried and the admin **cannot see** it (screen 32). Also not delivered: second channel, report-ready notice, screens 52 and 53, Maneeha's 3 page points. No real email, no scheduler. Javeria may set her share Done |
| S2-11 student dashboard | 8 | **Not yet.** The API now exists (contract 19, mine) and I have run it with the page | My own run of my own API does not count. Needs Maneeha's written run. No parent view, no student grades list, no choice of term (history is grouped by term) |
| S2-12 reports | 13 | **Not yet.** F1 is fixed | The fix is mine, in Abdul Rehman Javaid's module: the CSV starts with a UTF-8 byte order mark; test added; Excel on this laptop shows an accented and an Urdu name correctly. The report pages still need Maneeha's written run. PDF, grades report and charts are not delivered |
| S2-18 grades | 11 | Rejected, unchanged | No tutor grade pages, terms page or admin history page; none started today |
| S2-23 hardening | 7 | **Rejected** | Javeria's run of the login lockout (29 of 31): it survives a restart, so that criterion passes, **but 30 wrong guesses sent at the same instant had 19 passwords checked**. Her timing changes (forgot password, code resend) have no second-person run. Per-IP counters still in memory. The academy time zone and the other items are not done |

**Totals as of this note:** accepted 12 stories, **81 of 188** points. Not accepted 67 (S2-09, 11, 12, 16, 18, 20, 23). Not up for review 14 (S2-24, S2-26). Cut 26. 81 + 67 + 14 + 26 = 188. S2-19 is counted whole, as S2-08 and S2-15 were after their reductions; without Maneeha's cut page points the figure would be 78.

**PO decision on the lockout defect (Javeria's question):** it is not fixed today (Abdul Rehman Javaid's file, and he has finished). It is said at the Review as a known defect: the five-attempt limit holds for guesses one after another, not for a burst. It must be fixed before any real launch and belongs in the launch checklist.

**Rule for the Review morning:** if Maneeha's worklog shows a passing run of `/home` on the real API, S2-11 can be accepted in reduced scope (8); a passing run of the report pages does the same for S2-12 (13). Until it is written, both are shown as not accepted.

## Sprint-level criteria
| # | Criterion | Today |
|---|---|---|
| 5 | Class, tutor, schedule, invite and enroll a student | Maneeha's browser walk from empty is today's work; not written yet |
| 6 | Student sees attendance and upcoming classes | Works from an empty database in my run (Javeria saw the route answer 200, not judged); second person pending |
| 7 | Attendance report with CSV download | CSV now reads correctly in Excel; pages need the second person |
| 8 | Installable PWA | Not met, cut |

## Second-person run: S2-19 notifications (Javeria, contract 18)
Setup: empty database from `alembic upgrade head` (head 0007, `alembic check` clean), **no seed**: Platform Admin by command, then academy, admin, tutor, class, three students (one with an accented, one with an Urdu name) and parents through the API; own outbox; uvicorn 8077; console email backend; today = 2026-12-04. Written by SQL: the past sessions, one cancelled session, one deactivated parent and the temporary deactivation of a student. Script `qurat/live_d7.py` in the session scratchpad. The same script also checked my own dashboard and CSV; whole run **48 of 48** (an earlier run was 47 of 48: my script expected two upcoming sessions and forgot today's).

| Part | Checks | Result |
|---|---|---|
| Command | empty database; bad `--date` exit 1; database without tables exit 1 without traceback | Pass |
| Absence alerts | submit sends nothing; 4 absences give 8 mails (student and the active linked parent only); the cancelled session and the one 8 days old give none; wording; rows `email` / `sent`; second run nothing; corrected before the run: nothing; set absent again after an alert: nothing; two runs started together: one mail | Pass |
| Who gets nothing | other `--academy`, suspended academy, deactivated student (the alert goes after reactivation) | Pass |
| Fee reminders | admin button recorded and does not use up the automatic one; due in 4 days nothing; in 3 days 4 mails; due day nothing more; day after due 3 overdue mails, the invoice paid by test card skipped; no repeats | Pass |
| Failure | Brevo chosen without a key: rows `failed`, exit 2, no address or name in the output; the next good run does not resend; the admin button does; no address or body in the table | Pass |

Javeria also ran her own work on a fresh database today (67 of 67, her worklog); that is not a second person. Not run: a real email, a run interrupted halfway (a `pending` row), a failing absence alert (only failing reminders), PostgreSQL. There is no page to run.

**Remark R1 (Javeria, launch checklist):** `--date` really sends and records. A run with a future date on live data mails "due soon" or "overdue" early and uses up that reminder. It should be said where the command is described.

## For Abdul Rehman Javaid: stories that are accepted (candidates for Done at the Review)
S2-01, 02, 03, 04, 05, 06, 07, 08, 10, 14, 15, 19 (reduced). Done itself is set by each owner in the state files.
