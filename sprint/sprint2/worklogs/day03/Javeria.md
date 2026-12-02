## Javeria, Day 3 (Mon 30 Nov 2026)
**Done:**
- **S2-07, my part (API, contract 11):** new `app/join_requests/`: list, approve, reject, show and regenerate the academy code. List and claims use `pending_join_requests_query`, so they match the dashboard count. Approve and reject are one conditional UPDATE or DELETE with a row-count check; reject removes codes and reset links first, in the same transaction. Two new emails (approval names the academy, rejection is neutral). One router line in `main.py`. Published in the morning (standup update, contract 11 "API Built").
- **S2-14, my Day 3 part (contract 13.4):** fee structure list, create, edit, deactivate; invoice list with counts and filters, invoice detail (`app/billing/schemas.py`, `service.py`, `router.py`; `calc.py` used as it is). Fee rules I added, written into 13.4: 409 `fee_exists`, `fee_inactive`, `fee_in_use` (class and billing cycle are fixed once invoiced, because the unique key and the transfer rule read them).
- Contract v0.11. No model change, so no migration. Frontend not touched.

**Tests/verification (real runs):**
- New: `test_join_requests.py` **34 passed** (includes 10 rounds each of approve/approve, reject/reject, approve/reject with two connections to one SQLite file), `test_billing_api.py` **43 passed**.
- Whole backend, run in four groups of test files while teammates were working: 299 + 80 + 68 + 198 = **645 passed**, 0 failed.
- Live, S2-07: database from `alembic upgrade head` plus seed, uvicorn 8093, private outbox: sign-up and code for two applicants, list and dashboard count 2, approve (old cookie then opens the schedule), second approve 404, reject 204 (that cookie then 401), both emails read, regenerate, old code refused. No traceback.
- Live, S2-14: the same on 8095: fee create, duplicate 409, field errors, deactivate, `fee_in_use`. There is **no generation yet**, so I inserted one invoice by SQL to read the list and detail replies: 4500.50 at 16.5 % gives tax 742.58, total 5243.08, overdue.
- Servers stopped, ports 8093 and 8095 free. Scratch files only in the session scratchpad.

**S2-04 findings, settled with Abdul Rehman Javaid (his standup and worklog of today):**
| Finding | His answer | My check and answer |
|---|---|---|
| P1 second open admin link | Fixed: 409 `email_exists`, own message | Live: second academy with the same open address answers 409. **Accepted.** Remainder below |
| P2 failed resend kills the old link | Fixed: older link cancelled only after the send | Live with email failing: 201, `invitation_email_sent: false`, both invite rows still unused. **Accepted** |
| P3 screens 55 and 57 differ from the wireframes | Tabs are S2-22 and S2-21; no own admin column, no "Trial" | **Accepted** from my side (the SRS I know has no trial); the PO decides. Not re-run in a browser |
| P4 old messages stay until the next submit | Cosmetic, unchanged | **Accepted** |

Remainder of P1, he asked me to consider it (3.1 is my file): confirmed live that an Academy Admin can still invite an address that has an open admin invitation elsewhere (201). If that person accepts the second link first, the other academy's admin link dies and needs a resend to another address. I changed nothing: refusing it would tell an Academy Admin something about another academy's invitations. My proposal: 409 with the existing generic `email_exists` text, only when the open invitation is an Academy Admin one. Qurat ul Ain to decide; small change, Day 4.

**Second-person check for Abdul Rehman Javaid (S2-14 tables and `calc.py`):** I used both through my API and tests, and ran a probe: rounding 2.345 to 2.35 and 2.675 to 2.68; three lines of 0.10 at 5 % give one tax of 0.02 (per line would be 0.03); empty, negative, rate 101 and floats refused; the due day is unpaid, the next day overdue, paid late is paid; on a copy of a migrated database (head 0003) a duplicate (student, fee, period), a negative total, a zero fee and a weekly cycle are refused by the database. All as contract 13.1 and 13.2. His `test_billing*` tests passed in the full run. Not checked: PostgreSQL, migration downgrade by hand.

**Problems hit:** the social-address guard stopped my live-run script when I sent it through the shell, so I wrote it with the editor, as the protocol says. My billing test first imported a helper from `test_admin_classes.py` that is no longer there; it now has its own. The long test run was moved to the background after 3 minutes; I waited for it and ran the rest in shorter groups.
**Not done / limits:**
- **S2-07 is In Review, not Done:** no second person has run my API, and the page is Maneeha's. Races tested on SQLite only. Two regenerates at the same instant: the later one wins and the first admin sees a dead code until reload.
- **S2-14 is In Progress:** generation and the reminder are not built (rules in 13.3). No second person has run the APIs. Invoice list has no paging. Two identical fee creates at the same instant could both pass the name check.
- PO decision 6 (no reset link for an unfinished sign-up, own email) is not built; it does not block S2-03.
- S2-08 not started. S2-01 unchanged. **S2-20 stays Blocked:** no Brevo account or verified sender, no real email has ever been sent.
**Blocked on:** S2-20: Brevo account and verified sender (owner).
**Asks (for teammates):**
- Maneeha: please write down your run of section 11 when the page works against my API (that is the second-person run for S2-07), and tell me about any reply that is awkward for the page. Thank you for taking the S2-20 run.
- Qurat ul Ain: (1) decide the P1 remainder above. (2) Before I build generation: if a fee is deactivated and a replacement added inside a period that is already invoiced, the replacement is a new fee, so the unique key would not stop a second charge for that period. I propose: a new fee starts with the first period that has no invoice for the same student, class and cycle. Yes or no? (3) Pages 22 to 26: contract 13.4 is ready for fees, list and detail; the reminder button has no API yet. (4) S2-07 acceptance when Maneeha's page is there.
- Abdul Rehman Javaid: please be my second person for the S2-14 APIs once generation is in (or now for fees). Contract: I edited 11, 13, 13.4, the version line and the changelog.
**Plan for tomorrow:** S2-14 generation (function and command) and reminder; PO decision 6; S2-08 invitation list and resend if time allows.
**Hours:** worked about 4 of 4 planned
