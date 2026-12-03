"""Read side of grades: every row ever saved for one student, older values included (FR-3.4, FR-3.5).

`grade_history(db, student, class_ids=None)` returns the one reply shape of contract 15.4. `class_ids` limits the rows
to those classes (the tutor route passes the tutor's own classes). The academy is always the student's own, so a row
of another academy can never appear.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.models import Class, Enrollment, GradeRecord, Term, User


def grade_history(db: Session, student: User, class_ids: set[int] | None = None) -> dict:
    """Newest term first (by start date), then newest row first (highest id)."""
    recorder = aliased(User)
    query = (select(GradeRecord, Term, Class, recorder.full_name)
             .join(Enrollment, Enrollment.id == GradeRecord.enrollment_id)
             .join(Class, Class.id == Enrollment.class_id)
             .join(Term, Term.id == GradeRecord.term_id)
             .join(recorder, recorder.id == GradeRecord.recorded_by_user_id)
             .where(Enrollment.student_user_id == student.id, Class.academy_id == student.academy_id,
                    Term.academy_id == student.academy_id)
             .order_by(Term.start_date.desc(), GradeRecord.id.desc()))
    if class_ids is not None:
        query = query.where(Class.id.in_(class_ids))
    grades = [{
        "id": record.id,
        "term": {"id": term.id, "name": term.name},
        "class_id": cls.id,
        "class_name": cls.name,
        "subject": cls.subject,
        "title": record.title,
        "score": float(record.score),
        "remark": record.remark,
        "recorded_at": record.created_at.isoformat(),
        "recorded_by": recorded_by,
    } for record, term, cls, recorded_by in db.execute(query).all()]
    return {"student": {"id": student.id, "full_name": student.full_name}, "grades": grades}
