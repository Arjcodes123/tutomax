"""Compile the daily scrum transcript, board and burndown from agent files.

Usage: python compile_day.py N
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAM = ["ARJ", "Javeria", "Maneeha", "Quratulayn"]  # file names
SHOW = {"ARJ": "Abdul Rehman Javaid", "Quratulayn": "Qurat ul Ain"}  # display names
DATES = ["Tue 3 Nov", "Wed 4 Nov", "Thu 5 Nov", "Fri 6 Nov", "Mon 9 Nov",
         "Tue 10 Nov", "Wed 11 Nov", "Thu 12 Nov", "Fri 13 Nov", "Sat 14 Nov"]
POINTS = {
    "S1-01": 3, "S1-02": 5, "S1-03": 8, "S1-04": 2, "S1-05": 5, "S1-06": 5, "S1-07": 5, "S1-08": 3,
    "S1-09": 5, "S1-10": 5, "S1-11": 8, "S1-12": 5, "S1-13": 8, "S1-14": 8, "S1-15": 5,
    "S1-16": 5, "S1-17": 8, "S1-18": 5, "S1-19": 5,
}
TOTAL = sum(POINTS.values())


def read(p: Path) -> str:
    return p.read_text(encoding="utf8").strip() if p.exists() else "_(no entry)_"


def scrum(n: int) -> None:
    out = [f"# Daily Scrum, Day {n} ({DATES[n-1]})", "",
           "Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.", ""]
    for name in TEAM:
        out.append(read(ROOT / "standups" / f"day{n:02d}" / f"{name}.md"))
        out.append("")
    blockers = []
    for name in TEAM:
        t = read(ROOT / "standups" / f"day{n:02d}" / f"{name}.md")
        m = re.search(r"\*\*Blockers:\*\*\s*(.+)", t)
        if m and not m.group(1).strip().lower().startswith("none"):
            blockers.append(f"- {SHOW.get(name, name)}: {m.group(1).strip()}")
    out.append("### Impediments raised (Scrum Master's list)")
    out.extend(blockers or ["- None"])
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / f"daily-scrum-day{n:02d}.md").write_text("\n".join(out) + "\n", encoding="utf8")


def states() -> dict:
    merged = {}
    for name in TEAM:
        p = ROOT / "state" / f"{name}.json"
        if p.exists():
            try:
                for k, v in json.loads(p.read_text(encoding="utf8")).get("tasks", {}).items():
                    merged[k] = dict(v, owner=SHOW.get(name, name))
            except json.JSONDecodeError:
                pass
    return merged


def remaining(s: dict) -> int:
    total = 0
    for tid, pts in POINTS.items():
        t = s.get(tid)
        if not t:
            total += pts
        elif t.get("status") == "Done":
            total += 0
        else:
            total += int(t.get("points_remaining", pts))
    return total


def board(n: int) -> None:
    s = states()
    cols = ["To Do", "In Progress", "Blocked", "In Review", "Done"]
    lines = [f"# Sprint board after Day {n} ({DATES[n-1]})", "", "| " + " | ".join(cols) + " |",
             "|" + "---|" * len(cols)]
    buckets = {c: [] for c in cols}
    for tid in POINTS:
        t = s.get(tid, {"status": "To Do"})
        buckets[t.get("status", "To Do")].append(f"{tid} ({t.get('owner', '-')}, {POINTS[tid]}p)")
    height = max(len(v) for v in buckets.values())
    for i in range(height):
        lines.append("| " + " | ".join(buckets[c][i] if i < len(buckets[c]) else "" for c in cols) + " |")
    (ROOT / "reports" / f"board-day{n:02d}.md").write_text("\n".join(lines) + "\n", encoding="utf8")

    hist = ROOT / "reports" / "burndown.json"
    data = json.loads(hist.read_text(encoding="utf8")) if hist.exists() else {}
    data[str(n)] = remaining(s)
    hist.write_text(json.dumps(data, indent=1), encoding="utf8")
    rows = ["# Burndown (story points remaining)", "", "| Day | Date | Ideal | Actual |", "|---|---|---|---|"]
    for d in range(0, 11):
        ideal = round(TOTAL * (10 - d) / 10, 1)
        actual = TOTAL if d == 0 else data.get(str(d), "")
        date = "start" if d == 0 else DATES[d - 1]
        rows.append(f"| {d} | {date} | {ideal} | {actual} |")
    (ROOT / "reports" / "burndown.md").write_text("\n".join(rows) + "\n", encoding="utf8")
    print(f"Day {n}: {data[str(n)]} of {TOTAL} points remaining")


if __name__ == "__main__":
    n = int(sys.argv[1])
    scrum(n)
    board(n)
