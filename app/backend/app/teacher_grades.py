"""Tutor grade entry and history (S2-18, FR-3.2 to 3.5, contract 15.3 and 15.4, screens 38 to 40). Owner: Qurat ul Ain.

Rules:
- tutor role only; own classes only: another tutor's class of the academy 403, another academy's or unknown 404 (FR-3.3);
- the roster of a (class, term) is every enrollment of the class whose dates overlap the term;
- grade rows are append only (FR-3.4): a changed score or remark adds a row, the current grade is the highest id;
- one save is all or nothing: any bad row and nothing is written.
"""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr, field_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.timezone import today_for
from app.core.errors import ApiError
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.grades.history import grade_history
from app.invites.security import iso
from app.models import Class, Enrollment, GradeRecord, Role, Term, User
from app.models.grades import SCORE_MAX, SCORE_MIN
from app.terms.service import term_payload

router = APIRouter(prefix="/tutor", tags=["tutor: grades"])

tutor_required = require_roles(Role.TUTOR)
DEFAULT_TITLE = "Term grade"
TITLE_LENGTH, REMARK_LENGTH = 60, 500
OUT_OF_RANGE = "Score must be between 0 and 100."
TOO_PRECISE = "Use at most 2 decimals."
CHECK = "Please check the highlighted fields."


def _clean_title(value: str | None) -> str:
    title = (value or "").strip() or DEFAULT_TITLE
    if len(title) > TITLE_LENGTH:
        raise ApiError(422, "validation_error", CHECK, fields={"title": "Must be at most 60 characters."})
    return title


class GradeIn(BaseModel):
    enrollment_id: StrictInt = Field(ge=1, le=MAX_ID)
    # A number, never text or true/false. NaN and Infinity are refused here; the range is checked per row below.
    score: StrictInt | StrictFloat = Field(allow_inf_nan=False)
    remark: StrictStr | None = None

    @field_validator("remark")
    @classmethod
    def _remark(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if len(v) > REMARK_LENGTH:
            raise ValueError("Must be at most 500 characters.")
        return v or None


class GradesIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "term_id": 1, "title": "Test 1", "records": [{"enrollment_id": 1, "score": 78.5, "remark": "Good work"}]}]})

    term_id: StrictInt = Field(ge=1, le=MAX_ID)
    title: StrictStr | None = None
    records: list[GradeIn] = Field(min_length=1, max_length=500)


def _owned_class(db: Session, tutor: User, class_id: int) -> Class:
    cls = db.get(Class, class_id)
    if cls is None or cls.academy_id != tutor.academy_id:
        raise ApiError(404, "not_found", "We could not find that class.")
    if cls.tutor_user_id != tutor.id:
        raise ApiError(403, "forbidden", "You do not have access to this page.")
    return cls


def _own_term(db: Session, tutor: User, term_id: int) -> Term:
    term = db.get(Term, term_id)
    if term is None or term.academy_id != tutor.academy_id:
        raise ApiError(404, "not_found", "We could not find that term.")
    return term


def _roster(db: Session, cls: Class, term: Term) -> list[tuple[Enrollment, User]]:
    """Enrollments of the class that overlap the term, students of the class's own academy only, by name."""
    query = (select(Enrollment, User).join(User, User.id == Enrollment.student_user_id)
             .where(Enrollment.class_id == cls.id, User.academy_id == cls.academy_id,
                    Enrollment.start_date <= term.end_date,
                    or_(Enrollment.end_date.is_(None), Enrollment.end_date >= term.start_date))
             .order_by(User.full_name, Enrollment.start_date))
    return [(e, u) for e, u in db.execute(query)]


def _rows(db: Session, cls: Class, term: Term) -> list[GradeRecord]:
    """Every grade row of this class in this term, oldest first."""
    query = (select(GradeRecord).join(Enrollment, Enrollment.id == GradeRecord.enrollment_id)
             .where(Enrollment.class_id == cls.id, GradeRecord.term_id == term.id).order_by(GradeRecord.id))
    return list(db.scalars(query))


def _titles(rows: list[GradeRecord]) -> list[str]:
    """"Term grade" first, then the others in the order they were first used."""
    titles = [DEFAULT_TITLE]
    for row in rows:
        if row.title not in titles:
            titles.append(row.title)
    return titles


def _known_spelling(title: str, rows: list[GradeRecord]) -> str:
    """"test 1" means the existing "Test 1": two spellings must not become two assessments."""
    return next((t for t in _titles(rows) if t.casefold() == title.casefold()), title)


def _current(rows: list[GradeRecord], title: str) -> dict[int, GradeRecord]:
    return {r.enrollment_id: r for r in rows if r.title == title}  # oldest first, so the highest id wins


def _view(db: Session, cls: Class, term: Term, title: str) -> dict:
    rows = _rows(db, cls, term)
    title = _known_spelling(title, rows)
    current = _current(rows, title)
    students = []
    for enrollment, student in _roster(db, cls, term):
        grade = current.get(enrollment.id)
        students.append({"enrollment_id": enrollment.id, "student_id": student.id, "name": student.full_name,
                         "grade": None if grade is None else {
                             "score": float(grade.score), "remark": grade.remark,
                             "recorded_at": iso(grade.created_at)}})
    return {"class_id": cls.id, "class_name": cls.name, "term": term_payload(term, today_for(db, cls)), "title": title,
            "titles": _titles(rows), "students": students}


@router.get("/classes")
def my_classes(tutor: User = Depends(tutor_required), db: Session = Depends(get_db)):
    classes = db.scalars(select(Class).where(Class.tutor_user_id == tutor.id, Class.academy_id == tutor.academy_id)
                         .order_by(Class.name, Class.id))
    return {"classes": [{"id": c.id, "name": c.name, "subject": c.subject, "code": c.code, "is_active": c.is_active}
                        for c in classes]}


@router.get("/classes/{class_id}/grades")
def class_grades(class_id: int = Path(ge=1, le=MAX_ID), term_id: int = Query(ge=1, le=MAX_ID),
                 title: str | None = Query(None), tutor: User = Depends(tutor_required),
                 db: Session = Depends(get_db)):
    cls = _owned_class(db, tutor, class_id)
    return _view(db, cls, _own_term(db, tutor, term_id), _clean_title(title))


@router.put("/classes/{class_id}/grades")
def save_grades(body: GradesIn, class_id: int = Path(ge=1, le=MAX_ID), tutor: User = Depends(tutor_required),
                db: Session = Depends(get_db)):
    cls = _owned_class(db, tutor, class_id)
    term = _own_term(db, tutor, body.term_id)
    if not cls.is_active:
        raise ApiError(409, "class_inactive", "This class is no longer active.")
    title = _clean_title(body.title)
    names = {e.id: u.full_name for e, u in _roster(db, cls, term)}
    ids = [r.enrollment_id for r in body.records]
    if len(ids) != len(set(ids)):
        raise ApiError(422, "validation_error", "A student appears twice.", fields={"records": "A student appears twice."})
    if set(ids) - set(names):
        raise ApiError(422, "invalid_student", "Some students are not in this class for this term.",
                       fields={"records": "Reload the page and try again."})
    bad, scores = [], {}
    for r in body.records:
        # Compare before converting: a huge integer must not reach Decimal arithmetic or the database.
        if not SCORE_MIN <= r.score <= SCORE_MAX:
            bad.append({"enrollment_id": r.enrollment_id, "name": names[r.enrollment_id], "message": OUT_OF_RANGE})
            continue
        score = Decimal(str(r.score))
        if score != score.quantize(Decimal("0.01")):
            bad.append({"enrollment_id": r.enrollment_id, "name": names[r.enrollment_id], "message": TOO_PRECISE})
            continue
        scores[r.enrollment_id] = score.quantize(Decimal("0.01"))
    if bad:
        raise ApiError(422, "invalid_score", "Some scores cannot be saved. Nothing was saved.", rows=bad)
    rows = _rows(db, cls, term)
    title = _known_spelling(title, rows)
    current = _current(rows, title)
    for r in body.records:
        old = current.get(r.enrollment_id)
        if old is not None and old.score == scores[r.enrollment_id] and old.remark == r.remark:
            continue  # nothing changed: no new history row
        db.add(GradeRecord(enrollment_id=r.enrollment_id, term_id=term.id, title=title,
                           score=scores[r.enrollment_id], remark=r.remark, recorded_by_user_id=tutor.id))
    db.commit()
    return _view(db, cls, term, title)


@router.get("/students/{student_id}/grades")
def student_grades(student_id: int = Path(ge=1, le=MAX_ID), tutor: User = Depends(tutor_required),
                   db: Session = Depends(get_db)):
    """Only the rows of the tutor's own classes. A student of the academy who never was in one of them: 403."""
    student = db.get(User, student_id)
    if student is None or student.academy_id != tutor.academy_id or student.role != Role.STUDENT:
        raise ApiError(404, "not_found", "We could not find that student.")
    mine = set(db.scalars(select(Class.id).join(Enrollment, Enrollment.class_id == Class.id)
                          .where(Class.tutor_user_id == tutor.id, Class.academy_id == tutor.academy_id,
                                 Enrollment.student_user_id == student.id)))
    if not mine:
        raise ApiError(403, "forbidden", "You do not have access to this page.")
    return grade_history(db, student, class_ids=mine)
