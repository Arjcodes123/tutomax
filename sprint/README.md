# Tutomax Sprint 1: index of everything

Simulated two-week sprint (10 working days, Tue 3 Nov to Sat 14 Nov 2026, 12 calendar days) run by four agents playing
Abdul Rehman Javaid (Scrum Master, backend), Javeria (integrations), Maneeha (frontend) and Qurat ul Ain (Product Owner, teacher side).
Calendar time is simulated. The code and the documents are real.

## Read in this order
1. `planning/sprint-planning-meeting.md`: sprint planning transcript (3 Nov)
2. `planning/sprint-backlog.md`, `planning/calendar.md`, `planning/acceptance-criteria.md`
3. `reports/daily-scrum-day01.md` ... `daily-scrum-day10.md`: the daily scrum, three questions each, replies to each other
4. `reports/board-dayNN.md` and `reports/burndown.md`: sprint board after each day, burndown
5. `planning/scope-change-day04.md`: PO adds four stretch stories (80 to 103 points)
6. `reports/mid-sprint-checkin.md` (Day 5)
7. `reports/po-acceptance-day07.md`, `po-acceptance-final.md`: strict Product Owner acceptance
8. `reports/integration-report-day09.md`, `reports/demo-checklist.md`
9. `reports/sprint-review-meeting.md`, `reports/sprint-retrospective.md` (Day 10)
10. `planning/sprint2-candidates.md`: recommended Sprint 2 order (deadline 6 Dec)

Raw material: `standups/dayNN/<name>.md` (each person's standup), `worklogs/dayNN/<name>.md` (each person's
end-of-day note, including problems and review findings), `state/*.json` (task states used to build the board).
`PROTOCOL.md` is the rule book the agents followed. `tools/compile_day.py` builds the daily scrum, board and burndown.

## The product
`../app/backend` (FastAPI) and `../app/frontend` (React + TypeScript + Tailwind). Run guide: `../README.md`.
API contract: `../docs/api-contract.md`. Source documents: `../reference/`.

## Honest limits
Agents played the people, so "second-person runs" are other agents. Not verified: real phone, screen reader, git
repo and ignore rules, live Brevo email. Sprint 1 covers login, invite-based signup, OTP, forgot/reset password and the
teacher dashboard, plus attendance entry, hardening and dev tooling as stretch stories.
