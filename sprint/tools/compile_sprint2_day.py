"""Compile the Sprint 2 daily scrum, board, burndown and Trello import from the agent files.

Usage: python compile_sprint2_day.py N
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "sprint2"
TEAM = ["ARJ", "Javeria", "Maneeha", "Quratulayn"]
SHOW = {"ARJ": "Abdul Rehman Javaid", "Quratulayn": "Qurat ul Ain"}
DATES = ["Thu 26 Nov", "Fri 27 Nov", "Mon 30 Nov", "Tue 1 Dec", "Wed 2 Dec", "Thu 3 Dec", "Fri 4 Dec", "Sat 5 Dec"]
BACKLOG = json.loads((ROOT / "backlog.json").read_text(encoding="utf8"))["tasks"]
TOTAL = sum(t["points"] for t in BACKLOG)
COLS = ["To Do", "In Progress", "Blocked", "In Review", "Done", "Cut"]


def read(p):
    return p.read_text(encoding="utf8").strip() if p.exists() else "_(no entry)_"


def states():
    """task id -> {owner display name: {status, points_remaining}}"""
    merged = {}
    for name in TEAM:
        p = ROOT / "state" / f"{name}.json"
        if p.exists():
            for tid, v in json.loads(p.read_text(encoding="utf8")).get("tasks", {}).items():
                merged.setdefault(tid, {})[SHOW.get(name, name)] = v
    return merged


def summary(task, s):
    """Overall status of a story and the points remaining, from each owner's share."""
    if task.get("cut"):
        return "Cut", 0
    mine = s.get(task["id"], {})
    left, status = 0, []
    for owner, share in task["owners"].items():
        v = mine.get(owner)
        st = v["status"] if v else "To Do"
        status.append(st)
        left += 0 if st == "Done" else min(share, int(v.get("points_remaining", share)) if v else share)
    for owner, v in mine.items():  # a helper who is not a listed owner (second-person run)
        if owner not in task["owners"] and v["status"] != "To Do":
            status.append(v["status"])
    if all(x == "Done" for x in status):
        overall = "Done"
    elif "Blocked" in status:
        overall = "Blocked"
    elif all(x in ("In Review", "Done") for x in status):
        overall = "In Review"
    elif any(x != "To Do" for x in status):
        overall = "In Progress"
    else:
        overall = "To Do"
    return overall, left


def main(n):
    day = f"day{n:02d}"
    out = [f"# Sprint 2 Daily Scrum, Day {n} ({DATES[n-1]} 2026)", "",
           "Each person answers: what I did yesterday, what I will do today, what blocks me.", ""]
    blockers = []
    for name in TEAM:
        t = read(ROOT / "standups" / day / f"{name}.md")
        out += [t, ""]
        m = re.search(r"\*\*Blockers:\*\*\s*(.+)", t)
        if m and not m.group(1).strip().lower().startswith("none"):
            blockers.append(f"- {SHOW.get(name, name)}: {m.group(1).strip()}")
    out.append("### Impediments raised (Scrum Master's list)")
    out += blockers or ["- None"]
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / f"daily-scrum-{day}.md").write_text("\n".join(out) + "\n", encoding="utf8")

    s = states()
    buckets = {c: [] for c in COLS}
    remaining = 0
    trello = []
    for t in BACKLOG:
        overall, left = summary(t, s)
        remaining += left
        owners = ", ".join(t["owners"])
        buckets[overall].append(f"{t['id']} ({owners}, {t['points']}p, {left} left)")
        trello.append([f"{t['id']} {t['title']} ({t['points']} pts)",
                       f"Owners: {owners}. Refs: {t['refs']}. Planned days: {t['days']}. Depends on: {t['depends']}. "
                       f"Points remaining after Day {n}: {left}.",
                       overall, ";".join(t["owners"]) + ";Sprint2", "2026-12-05"])
    lines = [f"# Sprint 2 board after Day {n} ({DATES[n-1]})", ""]
    for c in COLS:
        lines += [f"## {c} ({len(buckets[c])})", ""] + [f"- {x}" for x in buckets[c]] + [""]
    (reports / f"board-{day}.md").write_text("\n".join(lines), encoding="utf8")

    hist = reports / "burndown.json"
    data = json.loads(hist.read_text(encoding="utf8")) if hist.exists() else {}
    data[str(n)] = remaining
    hist.write_text(json.dumps(data, indent=1), encoding="utf8")
    days = len(DATES)
    rows = ["# Sprint 2 burndown (story points remaining)", "", "| Day | Date | Ideal | Actual |", "|---|---|---|---|"]
    for d in range(days + 1):
        actual = TOTAL if d == 0 else data.get(str(d), "")
        rows.append(f"| {d} | {'start' if d == 0 else DATES[d-1]} | {round(TOTAL * (days - d) / days, 1)} | {actual} |")
    rows += ["", "Scope note: Day 1 was recorded against 179 points. On Day 2 Planning Poker raised the total to 188 "
             "(+9, see the sprint planning record). The ideal line uses the current total. On Day 5 the Product Owner "
             "cut S2-13, S2-17, S2-21, S2-22 and S2-25 (26 points); from Day 5 those points count as zero left, "
             "so the drop from Day 4 to Day 5 includes a scope cut, not only finished work."]
    (reports / "burndown.md").write_text("\n".join(rows) + "\n", encoding="utf8")
    with open(reports / "trello-import.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["Card Name", "Card Description", "List", "Labels", "Due Date"])
        w.writerows(trello)
    print(f"Day {n}: {remaining} of {TOTAL} points remaining;", {c: len(v) for c, v in buckets.items()})


if __name__ == "__main__":
    main(int(sys.argv[1]))
