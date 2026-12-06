"""Application settings. Values can be overridden with TUTOMAX_* environment variables."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]  # app/backend
DEV_SECRET_KEY = "dev-only-change-me-dev-only-change-me"


def database_url(url: str) -> str:
    """`postgres://` and `postgresql://` addresses (what hosting services hand out) use the installed psycopg 3 driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


@dataclass
class Settings:
    database_url: str = field(default_factory=lambda: database_url(os.getenv(
        "TUTOMAX_DATABASE_URL", f"sqlite:///{(BASE_DIR / 'tutomax.db').as_posix()}")))
    # Dev-only default. Production must set TUTOMAX_SECRET_KEY.
    secret_key: str = field(default_factory=lambda: os.getenv(
        "TUTOMAX_SECRET_KEY", DEV_SECRET_KEY))
    jwt_algorithm: str = "HS256"
    cookie_name: str = "tutomax_session"
    cookie_secure: bool = field(default_factory=lambda: os.getenv("TUTOMAX_COOKIE_SECURE", "0") == "1")
    # Default inactivity timeout (NFR-13); a SessionSetting row can override it per academy.
    idle_timeout_minutes: int = field(default_factory=lambda: int(os.getenv("TUTOMAX_IDLE_MINUTES", "30")))
    # Hard upper limit on a token's life regardless of activity.
    absolute_session_hours: int = 12
    # Demo/dev switch (review of S1-17): only when TUTOMAX_DEMO_MODE=1 may a request's ?today= override the server
    # date (read in teacher_api.py). Off by default, so production cannot be talked into marking attendance for a
    # future session. `dev.cmd` turns it on.
    demo_mode: bool = field(default_factory=lambda: os.getenv("TUTOMAX_DEMO_MODE", "0") == "1")
    # Where ConsoleEmailBackend writes dev emails. TUTOMAX_OUTBOX_DIR gives a private outbox (own tests, own demo).
    outbox_dir: Path = field(default_factory=lambda: Path(os.getenv("TUTOMAX_OUTBOX_DIR") or (BASE_DIR / "outbox")))


def production_problems(settings: "Settings | None" = None) -> list[str]:
    """Why this process must not start as production (empty list = fine). Used only when TUTOMAX_ENV=production, so a
    hosted copy can never run with the public development key, the demo clock or a cookie that is sent over plain HTTP."""
    s = settings or get_settings()
    problems = []
    if s.secret_key == DEV_SECRET_KEY or len(s.secret_key) < 32:
        problems.append("TUTOMAX_SECRET_KEY must be set to a secret of at least 32 characters (64 is better)")
    if s.demo_mode:
        problems.append("TUTOMAX_DEMO_MODE must be off (it lets a request choose the date)")
    if not s.cookie_secure:
        problems.append("TUTOMAX_COOKIE_SECURE must be 1 (the session cookie may only travel over HTTPS)")
    if not os.getenv("TUTOMAX_FRONTEND_URL", "").startswith("https://"):
        problems.append("TUTOMAX_FRONTEND_URL must be the public https:// address (links in emails use it)")
    if os.getenv("TUTOMAX_DISABLE_IP_LIMITS") == "1":
        problems.append("TUTOMAX_DISABLE_IP_LIMITS must not be set")
    return problems


def production_warnings(settings: "Settings | None" = None) -> list[str]:
    """Allowed, but the owner should know (shown in the log at start-up and on the Platform Admin health page)."""
    s = settings or get_settings()
    out = []
    if s.database_url.startswith("sqlite"):
        out.append("the database is SQLite: use PostgreSQL for real users")
    if (os.getenv("EMAIL_BACKEND") or "console").strip().lower() == "console":
        out.append("EMAIL_BACKEND is console: no email is sent")
    if (os.getenv("TUTOMAX_PAYMENT_GATEWAY") or "fake").strip().lower() == "fake":
        out.append("the payment gateway is the fake one: nobody pays real money")
    return out


def is_production() -> bool:
    return os.getenv("TUTOMAX_ENV", "").strip().lower() == "production"


def get_settings() -> Settings:
    return Settings()
