"""Sprint 2 test inventory (one row per test function) and a count per area.

Usage (from anywhere): python sprint/tools/sprint2_test_inventory.py
Needs: pytest (backend collection, no test is run) and node/vitest (`vitest list`, no test is run).
Writes submission/sprint2/Test_Inventory.csv (one row per test: suite, area, file, test_name, line, executed_cases)
and submission/sprint2/Test_Inventory_by_area.csv (files, test functions, executed cases per area).
`executed_cases` is the number of cases pytest/vitest would run for that function (parametrized tests expand).
Playwright specs in app/frontend/e2e are counted statically (they need a browser; not run by this script).
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
from collections import OrderedDict, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BE = ROOT / "app" / "backend"
FE = ROOT / "app" / "frontend"
OUT = ROOT / "submission" / "sprint2"

# file-name stem (backend) or folder/file (frontend) -> area. First match wins; unmatched files land in "Other".
AREAS = OrderedDict([
    ("Login, sessions, lockout", ["test_auth_", "test_login_lockout", "test_session_revocation", "test_auth/"]),
    ("Invitations", ["test_invites", "test_invitation", "invitations.test"]),
    ("Tutor sign-up, academy code, approval", ["test_signup", "test_join_requests", "signup.test", "join-requests.test"]),
    ("OTP and password reset", ["test_otp", "test_password_reset", "test_reset_unfinished", "test_rate_hits"]),
    ("Classes, schedule, enrollment", ["test_admin_classes", "test_admin_schedule", "test_enrollment", "classes.test",
                                       "schedule-enrollment.test"]),
    ("Tutor: schedule, attendance, grades", ["test_teacher", "test_attendance", "attendance.test"]),
    ("Terms and grades", ["test_terms", "test_grade_history", "test_billing_grade_models", "grades.test"]),
    ("Fees, invoices, billing", ["test_billing", "fees.test"]),
    ("Payments", ["test_payments"]),
    ("Reports", ["test_reports", "reports.test"]),
    ("Notifications and in-app alerts", ["test_notifications", "test_alerts", "notifications.test", "alerts.test"]),
    ("Emails", ["test_email"]),
    ("Backend end-to-end flows", ["test_e2e_flows"]),
    ("Parent links and parent dashboard", ["test_parent", "parent-links.test", "parent-home.test"]),
    ("Student dashboard", ["test_student", "student-home.test"]),
    ("Academy admin: dashboard, student detail", ["test_admin_dashboard", "test_admin_student", "admin.test"]),
    ("Audit trail and academy settings", ["test_audit", "audit.test", "test_command_timezone"]),
    ("Platform Admin: academies, users, health", ["test_platform", "platform"]),
    ("Deployment, database, migrations, seed", ["test_deployment", "test_devdb", "test_health", "test_migrations",
                                                 "test_postgres", "test_seed", "test_models", "test_auth_models",
                                                 "test_teacher_models", "test_auth_tokens"]),
    ("PWA", ["pwa"]),
    ("Shared UI, login pages, accessibility", ["auth-pages.test", "client.test", "ui-components.test"]),
    ("Browser end-to-end (Playwright, not run here)", ["e2e/"]),
])
# More specific names must be tried first for the model files that start with "test_auth_" / "test_teacher".
SPECIAL_FIRST = ["test_auth_models", "test_auth_tokens_models", "test_teacher_models", "test_billing_grade_models",
                 "test_auth_pending", "test_auth_revocation", "test_auth_user_ids"]


def area_of(rel: str) -> str:
    low = rel.lower()
    for name in SPECIAL_FIRST:
        if name in low:
            return "Deployment, database, migrations, seed" if "models" in name and "grade" not in name else (
                "Terms and grades" if "grade" in name else "Login, sessions, lockout")
    for area, keys in AREAS.items():
        if any(k in low for k in keys):
            return area
    return "Other"


def backend_rows():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=BE, capture_output=True, text=True)
    cases = defaultdict(int)
    for line in out.stdout.splitlines():
        m = re.match(r"^(tests/[\w./-]+\.py)::(\w+)", line)
        if m:
            cases[(m.group(1), m.group(2))] += 1
    lines = {}
    for f in sorted({k[0] for k in cases}):
        for no, text in enumerate((BE / f).read_text(encoding="utf8").splitlines(), 1):
            m = re.match(r"^\s*(?:async\s+)?def (test\w+)\(", text)
            if m:
                lines[(f, m.group(1))] = no
    rows = []
    for (f, name), n in sorted(cases.items()):
        rel = "app/backend/" + f
        rows.append(("backend (pytest)", area_of(f), rel, name, lines.get((f, name), ""), n))
    return rows


def frontend_rows():
    tmp = Path(tempfile.mkdtemp()) / "vlist.json"
    subprocess.run("npx vitest list --json " + str(tmp), cwd=FE, shell=True, capture_output=True, text=True)
    data = json.loads(tmp.read_text(encoding="utf8"))
    grouped = defaultdict(int)
    first = {}
    for item in data:
        rel = Path(item["file"]).as_posix().split("/app/frontend/")[-1]
        key = (rel, item["name"])
        grouped[key] += 1
        first[key] = item["location"]["line"]
    rows = [("frontend (vitest)", area_of(rel), "app/frontend/" + rel, name, first[(rel, name)], n)
            for (rel, name), n in sorted(grouped.items())]
    # Playwright specs: static count of test( / it( calls (not run here)
    for spec in sorted((FE / "e2e").glob("*.spec.ts")):
        for no, text in enumerate(spec.read_text(encoding="utf8").splitlines(), 1):
            m = re.match(r"^\s*test\(\s*['\"`](.+?)['\"`]", text)
            if m:
                rows.append(("browser (playwright, not run)", area_of("e2e/" + spec.name),
                             "app/frontend/e2e/" + spec.name, m.group(1), no, 1))
    return rows


def main():
    rows = backend_rows() + frontend_rows()
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "Test_Inventory.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["suite", "area", "file", "test_name", "line", "executed_cases"])
        w.writerows(rows)
    by = OrderedDict((a, {"files": set(), "functions": 0, "cases": 0, "be": 0, "fe": 0}) for a in list(AREAS) + ["Other"])
    for suite, area, f, _name, _line, n in rows:
        d = by[area]
        d["files"].add(f)
        d["functions"] += 1
        d["cases"] += n
        if suite.startswith("backend"):
            d["be"] += n
        elif suite.startswith("frontend"):
            d["fe"] += n
    with open(OUT / "Test_Inventory_by_area.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["area", "test_files", "test_functions", "executed_cases", "backend_cases", "frontend_cases"])
        for a, d in by.items():
            if d["functions"]:
                w.writerow([a, len(d["files"]), d["functions"], d["cases"], d["be"], d["fe"]])
        w.writerow(["TOTAL", len({f for r in rows for f in [r[2]]}), len(rows), sum(r[5] for r in rows),
                    sum(r[5] for r in rows if r[0].startswith("backend")),
                    sum(r[5] for r in rows if r[0].startswith("frontend"))])
    be = [r for r in rows if r[0].startswith("backend")]
    fe = [r for r in rows if r[0].startswith("frontend")]
    pw = [r for r in rows if r[0].startswith("browser")]
    print(f"backend: {len({r[2] for r in be})} files, {len(be)} functions, {sum(r[5] for r in be)} cases")
    print(f"frontend: {len({r[2] for r in fe})} files, {len(fe)} functions, {sum(r[5] for r in fe)} cases")
    print(f"playwright: {len({r[2] for r in pw})} files, {len(pw)} tests (static, not run)")
    if any(r[1] == "Other" for r in rows):
        print("Other:", sorted({r[2] for r in rows if r[1] == "Other"}))


if __name__ == "__main__":
    main()
