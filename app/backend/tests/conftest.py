import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db, make_engine
from app.main import app


def _test_database_url() -> str:
    """In-memory SQLite, or TUTOMAX_TEST_DATABASE_URL to run the same tests on another database (S2-16, PostgreSQL).
    Every test DROPS all tables there, so the database name must contain "test"."""
    url = os.getenv("TUTOMAX_TEST_DATABASE_URL")
    if not url:
        return "sqlite://"
    name = (make_url(url).database or "").replace("\\", "/").rsplit("/", 1)[-1]  # not a folder called "tests"
    if "test" not in name.lower():
        raise pytest.UsageError('TUTOMAX_TEST_DATABASE_URL: the database name must contain "test", '
                                'because its tables are dropped.')
    return url


@pytest.fixture()
def db_session():
    url = _test_database_url()
    engine = make_engine(url)
    if url != "sqlite://":
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield session
    session.close()
    if url != "sqlite://":
        Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _reset_login_limits():
    from app.auth.router import reset_rate_limits
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest.fixture(autouse=True)
def _reset_ip_limits():
    from app.otp.iplimit import reset_ip_limits
    reset_ip_limits()
    yield
    reset_ip_limits()


@pytest.fixture(autouse=True)
def _demo_mode_on(monkeypatch):
    """Tests use the ?today= demo clock a lot, so demo mode is on by default (Day 6). Tests of the production
    behaviour call monkeypatch.delenv("TUTOMAX_DEMO_MODE")."""
    monkeypatch.setenv("TUTOMAX_DEMO_MODE", "1")


@pytest.fixture(autouse=True)
def _private_outbox(monkeypatch, tmp_path):
    """Day 8 (Javeria): payment receipts and other emails sent through the default service must never write into the
    real app/backend/outbox. Each test gets its own folder and a fresh default service."""
    from app.email.service import set_email_service
    monkeypatch.setenv("TUTOMAX_OUTBOX_DIR", str(tmp_path / "outbox"))
    set_email_service(None)
    yield
    set_email_service(None)
