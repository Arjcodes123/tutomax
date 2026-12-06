"""S2-25: production settings guard, serving the built pages from the API, the start-up admin command, and the shape of
the deployment files (which cannot be built here: there is no Docker on the team's machine, see launch-checklist)."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, is_production, production_problems, production_warnings
from app.main import create_app, lifespan
from app.models import Role, User

ROOT = Path(__file__).resolve().parents[3]
GOOD = {"TUTOMAX_SECRET_KEY": "k" * 64, "TUTOMAX_COOKIE_SECURE": "1", "TUTOMAX_FRONTEND_URL": "https://tutomax.example.test"}


def _env(monkeypatch, **values):
    for name in ("TUTOMAX_SECRET_KEY", "TUTOMAX_COOKIE_SECURE", "TUTOMAX_FRONTEND_URL", "TUTOMAX_DEMO_MODE",
                 "TUTOMAX_DISABLE_IP_LIMITS", "TUTOMAX_ENV", "EMAIL_BACKEND", "TUTOMAX_PAYMENT_GATEWAY",
                 "TUTOMAX_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def test_good_settings_have_no_problems(monkeypatch):
    _env(monkeypatch, **GOOD)
    assert production_problems(Settings()) == []


@pytest.mark.parametrize("change,needle", [
    ({"TUTOMAX_SECRET_KEY": "short"}, "SECRET_KEY"),
    ({"TUTOMAX_COOKIE_SECURE": "0"}, "COOKIE_SECURE"),
    ({"TUTOMAX_DEMO_MODE": "1"}, "DEMO_MODE"),
    ({"TUTOMAX_FRONTEND_URL": "http://tutomax.example.test"}, "FRONTEND_URL"),
    ({"TUTOMAX_DISABLE_IP_LIMITS": "1"}, "IP_LIMITS"),
])
def test_each_unsafe_setting_is_named(monkeypatch, change, needle):
    _env(monkeypatch, **{**GOOD, **change})
    problems = production_problems(Settings())
    assert len(problems) == 1 and needle in problems[0]


def test_the_public_development_key_is_never_production(monkeypatch):
    _env(monkeypatch, TUTOMAX_COOKIE_SECURE="1", TUTOMAX_FRONTEND_URL="https://x.test")
    assert any("SECRET_KEY" in p for p in production_problems(Settings()))


def test_warnings_for_allowed_but_unfinished_choices(monkeypatch):
    _env(monkeypatch, **GOOD, TUTOMAX_DATABASE_URL="sqlite:///x.db")
    text = " ".join(production_warnings(Settings()))
    assert "SQLite" in text and "console" in text and "fake" in text
    _env(monkeypatch, **GOOD, TUTOMAX_DATABASE_URL="postgresql://u:p@h/db", EMAIL_BACKEND="brevo",
         TUTOMAX_PAYMENT_GATEWAY="paddle")
    assert production_warnings(Settings()) == []


@pytest.fixture(autouse=True)
def _own_database(monkeypatch):
    """lifespan checks the real dev database file, which may be stale or missing: give it a private fresh one."""
    import app.main as main_module
    from app.db.base import Base
    from app.db.session import make_engine
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(main_module, "engine", engine)


def _start(monkeypatch, **values):
    import asyncio
    _env(monkeypatch, TUTOMAX_ENV="production", **values)

    async def go():
        async with lifespan(create_app()):
            pass
    asyncio.run(go())


def test_the_server_refuses_to_start_in_production_with_unsafe_settings(monkeypatch):
    with pytest.raises(RuntimeError, match="Unsafe production settings.*SECRET_KEY"):
        _start(monkeypatch, TUTOMAX_COOKIE_SECURE="1", TUTOMAX_FRONTEND_URL="https://x.test")


def test_the_server_starts_in_production_with_safe_settings(monkeypatch):
    _start(monkeypatch, **GOOD)  # no exception


def test_development_is_not_blocked(monkeypatch):
    _env(monkeypatch)
    assert not is_production()
    import asyncio

    async def go():
        async with lifespan(create_app()):
            pass
    asyncio.run(go())


# ---- serving the built pages ----
@pytest.fixture()
def pages(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>home</html>")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("outside")
    monkeypatch.setenv("TUTOMAX_STATIC_DIR", str(tmp_path))
    return TestClient(create_app())


def test_pages_are_served_with_a_fallback_for_client_routes(pages):
    assert pages.get("/").text == "<html>home</html>"
    assert pages.get("/admin/dashboard").text == "<html>home</html>"  # a client-side route
    js = pages.get("/assets/app.js")
    assert js.text == "console.log(1)" and "immutable" in js.headers["cache-control"]
    assert pages.get("/").headers["cache-control"] == "no-cache"


def test_the_api_still_wins_and_an_unknown_api_path_is_json(pages):
    assert pages.get("/api/health").json() == {"status": "ok"}
    r = pages.get("/api/nothing-here")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    assert pages.get("/api").status_code == 404


@pytest.mark.parametrize("path", ["/..%2fsecret.txt", "/%2e%2e/secret.txt", "/assets/..%5c..%5csecret.txt",
                                  "/..%2f..%2f..%2fWindows%2fwin.ini"])
def test_a_path_outside_the_folder_gives_the_home_page_not_a_file(pages, path):
    r = pages.get(path)
    assert "outside" not in r.text and "[fonts]" not in r.text.lower()


def test_no_static_dir_means_no_catch_all(monkeypatch):
    monkeypatch.delenv("TUTOMAX_STATIC_DIR", raising=False)
    assert TestClient(create_app()).get("/anything").status_code == 404


def test_a_missing_build_is_an_error_at_start(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTOMAX_STATIC_DIR", str(tmp_path / "nope"))
    with pytest.raises(RuntimeError, match="npm run build"):
        create_app()


# ---- start-up admin command ----
def test_if_none_creates_once_and_then_leaves_it(tmp_path, monkeypatch, capsys):
    import app.db.session as session_module
    from app.db.base import Base
    from app.platform import create_admin

    engine = session_module.make_engine(f"sqlite:///{(tmp_path / 'a.db').as_posix()}")
    Base.metadata.create_all(engine)
    make = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(session_module, "engine", engine)
    monkeypatch.setattr(session_module, "SessionLocal", make)
    monkeypatch.setenv("TUTOMAX_PLATFORM_ADMIN_PASSWORD", "Start-1-pass")
    args = ["--email", "first@example-tutomax.test", "--name", "First Admin", "--if-none"]
    assert create_admin.main(args) == 0
    assert create_admin.main(["--email", "second@example-tutomax.test", "--name", "Second", "--if-none"]) == 0
    assert "already exists" in capsys.readouterr().out
    with make() as db:
        emails = db.scalars(select(User.email).where(User.role == Role.PLATFORM_ADMIN)).all()
    assert emails == ["first@example-tutomax.test"]
    engine.dispose()


# ---- the deployment files ----
def _read(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def test_the_deployment_files_exist_and_hold_no_secret():
    for name in ("Dockerfile", ".dockerignore", "render.yaml", "docker-compose.yml", ".env.example",
                 "scripts/docker-entrypoint.sh"):
        assert (ROOT / name).is_file(), name
    for name in ("Dockerfile", "render.yaml", "docker-compose.yml", ".env.example", "scripts/docker-entrypoint.sh"):
        text = _read(name)
        assert not re.search(r"(?i)(api[-_]?key|secret|password|token)\s*[:=]\s*[\"']?(?!\$|\{|<|change|your|example|placeholder|\s|$)[A-Za-z0-9+/_\-]{12,}",
                             text.replace("sync: false", "")), name
        assert "xkeysib" not in text and "sk_live" not in text


def test_render_yaml_is_valid_and_wired_to_production_settings():
    yaml = pytest.importorskip("yaml")
    doc = yaml.safe_load(_read("render.yaml"))
    web = next(s for s in doc["services"] if s["type"] == "web")
    env = {e["key"]: e for e in web["envVars"]}
    assert env["TUTOMAX_ENV"]["value"] == "production" and env["TUTOMAX_COOKIE_SECURE"]["value"] == "1"
    assert env["TUTOMAX_SECRET_KEY"].get("generateValue") is True and "value" not in env["TUTOMAX_SECRET_KEY"]
    assert env["TUTOMAX_DATABASE_URL"]["fromDatabase"]["name"] == doc["databases"][0]["name"]
    assert web["healthCheckPath"] == "/api/health"
    for key in ("BREVO_API_KEY", "TUTOMAX_FRONTEND_URL"):
        assert env[key].get("sync") is False  # the owner types it in the dashboard
    jobs = {s["name"] for s in doc["services"] if s["type"] == "cron"}
    assert len(jobs) == 2


def test_dockerfile_builds_pages_migrates_and_runs_one_process():
    text = _read("Dockerfile")
    assert "npm ci" in text and "npm run build" in text and "TUTOMAX_STATIC_DIR" in text
    assert "ENTRYPOINT" in text and "USER " in text
    entry = _read("scripts", "docker-entrypoint.sh")
    assert entry.index("alembic upgrade head") < entry.index("uvicorn")
    assert "--if-none" in entry and "--workers" not in entry


def test_compose_file_has_no_default_password():
    text = _read("docker-compose.yml")
    assert "${POSTGRES_PASSWORD:?" in text and "${TUTOMAX_SECRET_KEY:?" in text


def test_head_requests_work_for_monitors(pages):
    # uptime monitors and some load balancers send HEAD, not GET
    assert pages.head("/api/health").status_code == 200
    assert pages.head("/").status_code == 200
    assert pages.head("/assets/app.js").status_code == 200
