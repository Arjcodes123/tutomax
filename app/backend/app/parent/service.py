"""Parent-child links (Academy Admin side) and what a parent may read about a linked child (contract 20).

A link is valid only while both people are active members of one academy; every query below checks that again, so a
link that survived a deactivation shows nothing. The dashboard is the student's (`app.student.service.dashboard`) for
the child, plus the list of grades.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.errors import ApiError
from app.invites.security import iso
from app.models import Class, Enrollment, GradeRecord, ParentChild, Role, Term, User, UserStatus
from app.student import service as student_service


def _person(u: User) -> dict:
    return {"id": u.id, "full_name": u.full_name, "email": u.email}


def _usable(u: User | None, academy_id: int, role: Role) -> bool:
    return (u is not None and u.academy_id == academy_id and u.role == role and u.is_active
            and u.status == UserStatus.ACTIVE)


def _link_rows(db: Session, academy_id: int):
    parent, child = aliased(User), aliased(User)
    return db.execute(
        select(ParentChild, parent, child).join(parent, parent.id == ParentChild.parent_user_id)
        .join(child, child.id == ParentChild.child_user_id)
        .where(parent.academy_id == academy_id, child.academy_id == academy_id, parent.is_active.is_(True),
               child.is_active.is_(True))
        .order_by(parent.full_name, parent.id, child.full_name, child.id)).all()


def _link_dict(link: ParentChild, parent: User, child: User) -> dict:
    return {"id": link.id, "parent": _person(parent), "child": _person(child), "created_at": iso(link.created_at)}


def list_parents(db: Session, admin: User) -> list[dict]:
    parents = db.scalars(select(User).where(
        User.academy_id == admin.academy_id, User.role == Role.PARENT, User.is_active.is_(True),
        User.status == UserStatus.ACTIVE).order_by(User.full_name, User.id)).all()
    children: dict[int, list[dict]] = {}
    for link, parent, child in _link_rows(db, admin.academy_id):
        children.setdefault(parent.id, []).append({"id": child.id, "full_name": child.full_name})
    return [{**_person(p), "children": children.get(p.id, [])} for p in parents]


def list_links(db: Session, admin: User) -> list[dict]:
    return [_link_dict(*row) for row in _link_rows(db, admin.academy_id)]


def create_link(db: Session, admin: User, parent_id: int, child_id: int) -> dict:
    parent, child = db.get(User, parent_id), db.get(User, child_id)
    if not _usable(parent, admin.academy_id, Role.PARENT):
        raise ApiError(404, "not_found", "We could not find that parent.")
    if not _usable(child, admin.academy_id, Role.STUDENT):
        raise ApiError(404, "not_found", "We could not find that student.")
    link = ParentChild(parent_user_id=parent.id, child_user_id=child.id)
    db.add(link)
    try:
        db.commit()
    except IntegrityError:  # the unique pair: also two clicks at once
        db.rollback()
        raise ApiError(409, "already_linked", "This parent is already linked to this student.") from None
    db.refresh(link)
    return _link_dict(link, parent, child)


def remove_link(db: Session, admin: User, link_id: int) -> None:
    link = db.get(ParentChild, link_id)
    parent = db.get(User, link.parent_user_id) if link else None
    if link is None or parent is None or parent.academy_id != admin.academy_id:
        raise ApiError(404, "not_found", "We could not find that link.")
    db.delete(link)
    db.commit()


# ---- the parent's side


def _not_found_child() -> ApiError:
    return ApiError(404, "not_found", "We could not find that child.")


def linked_child(db: Session, parent: User, child_id: int) -> User:
    child = db.scalar(select(User).join(ParentChild, ParentChild.child_user_id == User.id).where(
        ParentChild.parent_user_id == parent.id, User.id == child_id, User.academy_id == parent.academy_id,
        User.role == Role.STUDENT, User.is_active.is_(True)))
    if child is None:
        raise _not_found_child()
    return child


def list_children(db: Session, parent: User, today: date) -> list[dict]:
    children = db.scalars(select(User).join(ParentChild, ParentChild.child_user_id == User.id).where(
        ParentChild.parent_user_id == parent.id, User.academy_id == parent.academy_id, User.role == Role.STUDENT,
        User.is_active.is_(True)).order_by(User.full_name, User.id)).all()
    out = []
    for child in children:
        names = db.scalars(select(Class.name).join(Enrollment, Enrollment.class_id == Class.id).where(
            Enrollment.student_user_id == child.id, Class.academy_id == parent.academy_id, Class.is_active.is_(True),
            Enrollment.start_date <= today).where(
            (Enrollment.end_date.is_(None)) | (Enrollment.end_date >= today)).order_by(Class.name)).all()
        out.append({"id": child.id, "full_name": child.full_name, "class_names": list(dict.fromkeys(names))})
    return out


def _grades(db: Session, child: User) -> list[dict]:
    rows = db.execute(
        select(GradeRecord, Class.name, Term.name).join(Enrollment, Enrollment.id == GradeRecord.enrollment_id)
        .join(Class, Class.id == Enrollment.class_id).join(Term, Term.id == GradeRecord.term_id)
        .where(Enrollment.student_user_id == child.id, Class.academy_id == child.academy_id,
               Term.academy_id == child.academy_id).order_by(GradeRecord.id.desc())).all()
    seen, out = set(), []
    for record, class_name, term_name in rows:  # newest first, so the first of each key is the current grade
        key = (record.enrollment_id, record.term_id, record.title)
        if key in seen:
            continue
        seen.add(key)
        out.append({"score": float(record.score), "title": record.title, "class_name": class_name,
                    "term_name": term_name, "remark": record.remark, "recorded_at": iso(record.created_at)})
    return out


def child_dashboard(db: Session, parent: User, child_id: int, today: date) -> dict:
    child = linked_child(db, parent, child_id)
    return {**student_service.dashboard(db, child, today), "grades": _grades(db, child)}
