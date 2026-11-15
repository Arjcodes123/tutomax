import json

import pytest

from app.email import (BrevoEmailBackend, ConsoleEmailBackend, EmailError, EmailMessage, EmailService,
                       build_backend, templates)


def test_console_backend_writes_json(tmp_path):
    be = ConsoleEmailBackend(tmp_path)
    ref = be.send(templates.otp_email("tutor@example.com", "123456"))
    data = json.loads((tmp_path / ref).read_text(encoding="utf-8"))
    assert data["to"] == "tutor@example.com"
    assert data["kind"] == "otp"
    assert data["meta"]["otp"] == "123456"
    assert "123456" in data["body_text"]


def test_latest_and_filtering(tmp_path):
    be = ConsoleEmailBackend(tmp_path)
    be.send(templates.otp_email("a@example.com", "111111"))
    be.send(templates.otp_email("b@example.com", "222222"))
    be.send(templates.otp_email("a@example.com", "333333"))
    assert be.latest(to="A@example.com", kind="otp")["meta"]["otp"] == "333333"
    assert len(be.list_messages(to="a@example.com")) == 2
    assert be.latest(kind="invite") is None
    be.clear()
    assert be.list_messages() == []


def test_templates_kinds():
    inv = templates.invite_email("x@example.com", "Sara", "Bright Academy", "Tutor", "http://l/accept?token=t")
    rst = templates.password_reset_email("x@example.com", "http://l/reset?token=t")
    assert inv.kind == "invite" and "Bright Academy" in inv.subject
    assert rst.kind == "password_reset" and "24 hours" in rst.body_text


def test_invalid_message():
    with pytest.raises(ValueError):
        EmailMessage(to="not-an-email", subject="s", body_text="b")
    with pytest.raises(ValueError):
        EmailMessage(to="a@b.com", subject="", body_text="b")


def test_service_delegates(tmp_path):
    svc = EmailService(ConsoleEmailBackend(tmp_path))
    svc.send(templates.otp_email("a@example.com", "999999"))
    assert len(list(tmp_path.glob("*.json"))) == 1


def test_brevo_is_stub():
    with pytest.raises(EmailError):
        BrevoEmailBackend().send(templates.otp_email("a@example.com", "1"))


def test_build_backend(monkeypatch):
    assert isinstance(build_backend("console"), ConsoleEmailBackend)
    assert isinstance(build_backend("brevo"), BrevoEmailBackend)
    with pytest.raises(ValueError):
        build_backend("smtp")
    monkeypatch.setenv("EMAIL_BACKEND", "brevo")
    assert isinstance(build_backend(), BrevoEmailBackend)


def test_outbox_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("TUTOMAX_OUTBOX_DIR", str(tmp_path / "ob"))
    ref = ConsoleEmailBackend().send(templates.otp_email("a@example.com", "1"))
    assert (tmp_path / "ob" / ref).exists()


def test_settings_outbox_dir_follows_env(tmp_path, monkeypatch):
    from app.core.config import BASE_DIR, get_settings
    monkeypatch.delenv("TUTOMAX_OUTBOX_DIR", raising=False)
    assert get_settings().outbox_dir == BASE_DIR / "outbox"
    monkeypatch.setenv("TUTOMAX_OUTBOX_DIR", str(tmp_path / "private"))
    assert get_settings().outbox_dir == tmp_path / "private"
    assert ConsoleEmailBackend().outbox_dir == tmp_path / "private"
