"""Edit a term (S2-18, contract 15.2). Create and list are in `app/terms/`; this is the missing half of the admin's
terms page. Same rules as create: unique name in the academy (ignoring capitals), no overlap with another term.
Grades and attendance point at the term by id, so renaming or moving a term never loses a row."""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import Academy, Term, User
from app.terms.schemas import TermIn
from app.terms.service import term_payload


def update_term(db: Session, admin: User, term_id: int, data: TermIn, today: date) -> dict:
    term = db.get(Term, term_id)
    if term is None or term.academy_id != admin.academy_id:
        raise ApiError(404, "not_found", "We could not find that term.")
    if data.end_date < data.start_date:
        raise ApiError(422, "validation_error", "Please check the highlighted fields.",
                       fields={"end_date": "The end date cannot be before the start date."})
    db.execute(select(Academy.id).where(Academy.id == admin.academy_id).with_for_update())  # as in create_term
    others = (Term.academy_id == admin.academy_id, Term.id != term.id)
    if db.scalar(select(Term.id).where(*others, func.lower(Term.name) == data.name.lower()).limit(1)):
        message = "Your academy already has a term with this name."
        raise ApiError(409, "term_exists", message, fields={"name": message})
    other = db.scalar(select(Term).where(*others, Term.start_date <= data.end_date, Term.end_date >= data.start_date)
                      .order_by(Term.start_date).limit(1))
    if other is not None:
        message = f"These dates overlap {other.name} ({other.start_date} to {other.end_date})."
        raise ApiError(409, "term_overlap", message, fields={"start_date": message})
    term.name, term.start_date, term.end_date = data.name, data.start_date, data.end_date
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        message = "Your academy already has a term with this name."
        raise ApiError(409, "term_exists", message, fields={"name": message})
    return term_payload(term, today)
