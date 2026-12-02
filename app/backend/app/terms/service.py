"""Terms of one academy. They never overlap, so a date belongs to at most one term."""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import Academy, Term
from app.terms.schemas import TermIn


def term_payload(term: Term, today: date) -> dict:
    """The term object of contract 15.2, also for the grade replies."""
    return {"id": term.id, "name": term.name, "start_date": term.start_date.isoformat(),
            "end_date": term.end_date.isoformat(), "is_current": term.contains(today)}


def list_terms(db: Session, academy_id: int, today: date) -> list[dict]:
    """Newest first."""
    query = select(Term).where(Term.academy_id == academy_id).order_by(Term.start_date.desc())
    return [term_payload(t, today) for t in db.scalars(query)]


def _exists() -> ApiError:
    message = "Your academy already has a term with this name."
    return ApiError(409, "term_exists", message, fields={"name": message})


def create_term(db: Session, academy_id: int, data: TermIn, today: date) -> dict:
    if data.end_date < data.start_date:
        raise ApiError(422, "validation_error", "Please check the highlighted fields.",
                       fields={"end_date": "The end date cannot be before the start date."})
    # Locks the academy row until commit, so two requests cannot both pass the overlap check (PostgreSQL; SQLite
    # ignores it).
    db.execute(select(Academy.id).where(Academy.id == academy_id).with_for_update())
    own = Term.academy_id == academy_id
    if db.scalar(select(Term.id).where(own, func.lower(Term.name) == data.name.lower()).limit(1)):
        raise _exists()
    other = db.scalar(select(Term).where(own, Term.start_date <= data.end_date, Term.end_date >= data.start_date)
                      .order_by(Term.start_date).limit(1))
    if other is not None:
        message = f"These dates overlap {other.name} ({other.start_date} to {other.end_date})."
        raise ApiError(409, "term_overlap", message, fields={"start_date": message})
    term = Term(academy_id=academy_id, name=data.name, start_date=data.start_date, end_date=data.end_date)
    db.add(term)
    try:
        db.commit()
    except IntegrityError:  # the same name saved at the same moment
        db.rollback()
        raise _exists()
    return term_payload(term, today)
