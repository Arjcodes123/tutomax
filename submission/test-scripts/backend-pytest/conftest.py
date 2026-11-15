import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db, make_engine
from app.main import app


@pytest.fixture()
def db_session():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield session
    session.close()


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
