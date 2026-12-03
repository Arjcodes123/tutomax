"""GET /api/admin/dashboard (contract 12.1, S2-10, FR-1.6, screens 09 and 10). Every count is filtered by the admin's
own academy. Billing figures (Day 5): `currency`, `revenue_mtd`, `overdue_invoices`."""
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import distinct, func, or_, select
from sqlalchemy.orm import Session

from app.billing.calc import money
from app.models import Class, Enrollment, Invoice, Role, User, UserStatus


def pending_join_requests_query(academy_id: int):
    """Who counts as a join request (contract 11): a pending tutor of this academy who has entered the email code."""
    return select(User).where(
        User.academy_id == academy_id, User.role == Role.TUTOR, User.status == UserStatus.PENDING,
        User.email_verified.is_(True), User.is_active.is_(True))


def dashboard(db: Session, admin: User, today: date) -> dict:
    mine_active = (Class.academy_id == admin.academy_id, Class.is_active.is_(True))
    classes = db.scalar(select(func.count()).select_from(Class).where(*mine_active))
    students = db.scalar(
        select(func.count(distinct(Enrollment.student_user_id)))
        .join(Class, Class.id == Enrollment.class_id)
        .join(User, User.id == Enrollment.student_user_id)
        .where(*mine_active, User.academy_id == admin.academy_id, Enrollment.start_date <= today,
               or_(Enrollment.end_date.is_(None), Enrollment.end_date >= today)))
    pending = db.scalar(select(func.count()).select_from(pending_join_requests_query(admin.academy_id).subquery()))
    # Revenue: the totals (tax included, as invoiced) of this academy's invoices paid since the 1st of this month.
    # Overdue: not paid and past the due date (the due day itself is still unpaid, as in billing.calc).
    month_start = datetime.combine(today.replace(day=1), time.min, tzinfo=timezone.utc)
    mine = Invoice.academy_id == admin.academy_id
    # SUM may come back as a float on SQLite, so it goes through str() into a Decimal before money().
    revenue = db.scalar(select(func.sum(Invoice.total)).where(mine, Invoice.paid_at.is_not(None), Invoice.paid_at >= month_start))
    overdue = db.scalar(select(func.count()).select_from(Invoice).where(mine, Invoice.paid_at.is_(None), Invoice.due_date < today))
    return {"academy_name": admin.academy.name, "active_classes": classes, "enrolled_students": students,
            "pending_join_requests": pending, "currency": admin.academy.currency,
            "revenue_mtd": str(money(Decimal(str(revenue or 0)))), "overdue_invoices": overdue}
