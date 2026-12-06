"""GET /api/admin/reports/{attendance|revenue} (contract 17). Academy Admin only, own academy only.
`?format=csv` returns the same rows as a CSV file to save (FR-7.4)."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.timezone import today_for
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.models import Role, User
from app.reports import service

router = APIRouter(prefix="/admin/reports", tags=["admin: reports"])

admin_required = require_roles(Role.ACADEMY_ADMIN)


def _params(scope: Literal["academy", "class", "student"] = "academy",
            period: Literal["monthly", "quarterly", "custom"] = "monthly",
            start_date: date = Query(...), end_date: date | None = None,
            class_id: int | None = Query(None, ge=1, le=MAX_ID),
            student_user_id: int | None = Query(None, ge=1, le=MAX_ID),
            format: Literal["json", "csv"] = "json"):
    return scope, period, start_date, end_date, class_id, student_user_id, format


def _report(kind: str, p, admin: User, db: Session):
    scope, period, start_date, end_date, class_id, student_user_id, fmt = p
    start, end = service.resolve_period(period, start_date, end_date)
    build = service.attendance_report if kind == "attendance" else service.revenue_report
    report = build(db, admin, today_for(db, admin), scope, class_id, student_user_id, start, end)
    if fmt == "csv":
        name = f"{kind}-report-{start.isoformat()}-to-{end.isoformat()}.csv"
        return Response(service.to_csv(report), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{name}"'})
    return report


@router.get("/attendance")
def attendance(p=Depends(_params), admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return _report("attendance", p, admin, db)


@router.get("/revenue")
def revenue(p=Depends(_params), admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    return _report("revenue", p, admin, db)
