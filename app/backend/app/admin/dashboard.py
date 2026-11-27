"""GET /api/admin/dashboard (contract 12.1, S2-10, FR-1.6, screens 09 and 10). Every count is filtered by the admin's
own academy; billing figures are added later as new keys."""
from datetime import date

from sqlalchemy import distinct, func, or_, select
from sqlalchemy.orm import Session

from app.models import Class, Enrollment, Role, User, UserStatus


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
    return {"academy_name": admin.academy.name, "active_classes": classes, "enrolled_students": students,
            "pending_join_requests": pending}
