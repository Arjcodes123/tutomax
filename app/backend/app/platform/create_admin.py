"""Create a Platform Admin (FR-1.2, CR-01 section 4: by command, never by a form).

    python -m app.platform.create_admin --email you@example.test --name "Your Name"     (from app/backend)

The password is asked twice without echo. For scripts set TUTOMAX_PLATFORM_ADMIN_PASSWORD instead; it is
deliberately not a command-line option (those end up in shell history). The password is never printed.
"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers tables)
from app.core.security import hash_password, password_problem
from app.models import Role, User

PASSWORD_ENV = "TUTOMAX_PLATFORM_ADMIN_PASSWORD"
EXISTS = "An account with this email already exists. Nothing was changed."


def create_platform_admin(db: Session, email: str, full_name: str, password: str) -> User:
    """Raises ValueError with a readable message. Never changes an existing account."""
    email, full_name = email.strip().lower(), full_name.strip()
    local, _, domain = email.partition("@")
    if not local or not domain or "@" in domain or " " in email or len(email) > 254:
        raise ValueError("Enter a valid email address.")
    if not full_name or len(full_name) > 200:
        raise ValueError("Name is required (at most 200 characters).")
    problem = password_problem(password)
    if problem:
        raise ValueError(f"Password: {problem}")
    if db.scalar(select(User).where(User.email == email)):
        raise ValueError(EXISTS)
    user = User(academy_id=None, email=email, full_name=full_name, role=Role.PLATFORM_ADMIN,
                password_hash=hash_password(password), is_active=True, email_verified=True)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError(EXISTS)
    return user


def _ask_password() -> str:
    given = os.getenv(PASSWORD_ENV)
    if given:
        return given
    first = getpass.getpass("Password: ")
    if getpass.getpass("Repeat password: ") != first:
        raise ValueError("Passwords do not match.")
    return first


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.platform.create_admin",
                                     description="Create a Platform Admin account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--if-none", action="store_true",
                        help="do nothing (exit 0) when a Platform Admin already exists; for a start-up script")
    args = parser.parse_args(argv)

    from app.db import session as db_session
    from app.db.devdb import fix_hint, schema_problems
    db_session.create_dev_schema(db_session.engine)  # an empty SQLite file works as it is
    problems = schema_problems(db_session.engine)
    if problems:
        print("The database is out of date (" + "; ".join(problems) + "). " + fix_hint(db_session.engine), file=sys.stderr)
        return 1
    if args.if_none:
        with db_session.SessionLocal() as db:
            if db.scalar(select(User.id).where(User.role == Role.PLATFORM_ADMIN).limit(1)) is not None:
                print("A Platform Admin already exists. Nothing was changed.")
                return 0
    try:
        with db_session.SessionLocal() as db:
            user = create_platform_admin(db, args.email, args.name, _ask_password())
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Platform Admin created: {user.email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
