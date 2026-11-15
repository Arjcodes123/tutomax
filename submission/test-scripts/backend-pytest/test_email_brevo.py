"""Brevo adapter tests with a mocked HTTP layer (Day 6 spec, Day 7 adapter, Javeria).

They inject `httpx.MockTransport` through the `client=` seam, so nothing here touches the network. Until now
the adapter was a stub and most tests were strict xfail; on Day 7 the adapter was implemented and the markers removed.
NOT covered: the real Brevo API (no account/key yet). Reference: https://developers.brevo.com/reference/sendtransacemail
"""
import json
import logging

import httpx
import pytest

from app.email import BrevoEmailBackend, EmailError, EmailService, build_backend, templates

URL = "https://api.brevo.com/v3/smtp/email"


def _backend(handler, **kw):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return BrevoEmailBackend(api_key=kw.pop("api_key", "test-key-123"), sender="no-reply@tutomax.test", client=client, **kw)


# ---- construction and factory
def test_building_the_backend_does_no_http(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("constructing the backend must not touch the network")
    monkeypatch.setattr(httpx.Client, "send", boom)
    BrevoEmailBackend(api_key="k")


def test_factory_builds_brevo_from_env(monkeypatch):
    monkeypatch.setenv("EMAIL_BACKEND", "brevo")
    monkeypatch.setenv("BREVO_API_KEY", "test-key-123")
    be = build_backend()
    assert isinstance(be, BrevoEmailBackend) and be.api_key == "test-key-123"


# ---- request and error handling
def test_send_posts_the_brevo_payload_and_returns_message_id():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"], seen["method"] = str(request.url), request.method
        seen["headers"], seen["json"] = request.headers, json.loads(request.content)
        return httpx.Response(201, json={"messageId": "<202611100000.1@smtp-relay.brevo.com>"})

    ref = _backend(handler).send(templates.otp_email("tutor@example.com", "123456"))
    assert ref == "<202611100000.1@smtp-relay.brevo.com>"
    assert seen["method"] == "POST" and seen["url"] == URL
    assert seen["headers"]["api-key"] == "test-key-123"
    assert seen["headers"]["content-type"].startswith("application/json")
    body = seen["json"]
    assert body["sender"]["email"] == "no-reply@tutomax.test"
    assert body["to"] == [{"email": "tutor@example.com"}]
    assert body["subject"] == "Your Tutomax verification code" and "123456" in body["textContent"]


def test_html_body_is_sent_only_when_present():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(201, json={"messageId": "x"})

    be = _backend(handler)
    be.send(templates.otp_email("a@example.com", "111111"))
    assert "htmlContent" not in bodies[0]


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500, 503])
def test_http_errors_become_email_error_without_leaking_the_key(status):
    def handler(request):
        return httpx.Response(status, json={"code": "unauthorized", "message": "Key not found"})

    with pytest.raises(EmailError) as exc:
        _backend(handler).send(templates.otp_email("a@example.com", "111111"))
    assert str(status) in str(exc.value)
    assert "test-key-123" not in str(exc.value) and "111111" not in str(exc.value)


def test_network_failure_becomes_email_error():
    def handler(request):
        raise httpx.ConnectError("no route")

    with pytest.raises(EmailError):
        _backend(handler).send(templates.otp_email("a@example.com", "111111"))


def test_missing_api_key_fails_before_any_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(201, json={"messageId": "x"})

    with pytest.raises(EmailError, match="BREVO_API_KEY"):
        _backend(handler, api_key=None).send(templates.otp_email("a@example.com", "111111"))
    assert calls == []


def test_service_logs_neither_otp_nor_key(caplog):
    def handler(request):
        return httpx.Response(201, json={"messageId": "m-1"})

    caplog.set_level(logging.DEBUG)
    EmailService(_backend(handler)).send(templates.otp_email("a@example.com", "987654"))
    assert "987654" not in caplog.text and "test-key-123" not in caplog.text


@pytest.mark.parametrize("answer", [httpx.Response(201, json={}), httpx.Response(201, text="not json"),
                                    httpx.Response(200, json={"messageId": "x"})])
def test_unexpected_success_shapes_are_email_errors(answer):
    with pytest.raises(EmailError):
        _backend(lambda request: answer).send(templates.otp_email("a@example.com", "111111"))


def test_sender_comes_from_env(monkeypatch):
    monkeypatch.setenv("EMAIL_BACKEND", "brevo")
    monkeypatch.setenv("BREVO_SENDER", "hello@tutomax.test")
    assert build_backend().sender == "hello@tutomax.test"


def test_default_backend_is_still_console(monkeypatch):
    from app.email import ConsoleEmailBackend
    monkeypatch.delenv("EMAIL_BACKEND", raising=False)
    assert isinstance(build_backend(), ConsoleEmailBackend)
