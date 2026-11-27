"""LinkedIn profile address (CR-01 rule 7, contract 10.2) and its use on invitation acceptance (3.3, FR-1.12).
All handles here are made up."""
from datetime import timedelta

import pytest

from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.security import hash_token
from app.models import Academy, Invitation, Role, User, UserStatus
from app.models.base_mixins import utcnow
from app.signup.linkedin import LINKEDIN_MESSAGE, normalise_linkedin_url

STORED = "https://www.linkedin.com/in/example-sara"


@pytest.mark.parametrize("typed", [
    "linkedin.com/in/example-sara",
    "www.linkedin.com/in/example-sara",
    "https://linkedin.com/in/example-sara",
    "https://www.linkedin.com/in/example-sara",
    "https://www.linkedin.com/in/example-sara/",
    "pk.linkedin.com/in/example-sara",
    "https://uk.linkedin.com/in/example-sara/",
    "HTTPS://WWW.LinkedIn.COM/in/example-sara",
    "  linkedin.com/in/example-sara  ",
    "\tlinkedin.com/in/example-sara\n",
])
def test_accepted_forms_are_stored_one_way(typed):
    assert normalise_linkedin_url(typed) == STORED


@pytest.mark.parametrize("handle", ["abc", "a" * 100, "Example_Sara-99", "example-%C3%A9"])
def test_handle_is_kept_as_typed(handle):
    assert normalise_linkedin_url(f"linkedin.com/in/{handle}") == f"https://www.linkedin.com/in/{handle}"
    assert len(normalise_linkedin_url(f"linkedin.com/in/{handle}")) <= 200  # the column size


@pytest.mark.parametrize("typed", [
    "", "   ", "example-sara", "linkedin.com", "linkedin.com/in/", "linkedin.com/in",
    # other schemes
    "http://linkedin.com/in/example-sara", "ftp://linkedin.com/in/example-sara", "javascript:alert(1)",
    "javascript://linkedin.com/in/example-sara", "//linkedin.com/in/example-sara", "https:/linkedin.com/in/example-sara",
    # not a personal profile
    "linkedin.com/company/example-co", "linkedin.com/school/example-school", "linkedin.com/pub/example-sara",
    "linkedin.com/IN/example-sara", "linkedin.com/feed/", "linkedin.com//in/example-sara",
    # look-alike and foreign domains
    "linkedin.com.example.test/in/example-sara", "notlinkedin.com/in/example-sara",
    "evil-linkedin.com/in/example-sara", "linkedin.co/in/example-sara", "linkedin.comm/in/example-sara",
    "linkedln.com/in/example-sara", "linkedin-com.test/in/example-sara", "example.test/linkedin.com/in/example-sara",
    "https://example.test/?u=linkedin.com/in/example-sara", "https://linkedin.com@example.test/in/example-sara",
    "https://example.test@linkedin.com/in/example-sara", "linkedin．com/in/example-sara",
    "lınkedin.com/in/example-sara", "linKedin.com/in/example-sara",
    # other subdomains
    "mobile.linkedin.com/in/example-sara", "www.pk.linkedin.com/in/example-sara", "a.linkedin.com/in/example-sara",
    "p1.linkedin.com/in/example-sara", ".linkedin.com/in/example-sara",
    # port, extra path, query, fragment
    "linkedin.com:443/in/example-sara", "linkedin.com/in/example-sara/details", "linkedin.com/in/example-sara//",
    "linkedin.com/in/example-sara?trk=abc", "linkedin.com/in/example-sara#top",
    "linkedin.com/in/example-sara/../../company/x",
    # handle rules
    "linkedin.com/in/ab", "linkedin.com/in/" + "a" * 101, "linkedin.com/in/example sara",
    "linkedin.com/in/example.sara", "linkedin.com/in/exampleé", "linkedin.com/in/<script>",
    "linkedin.com/in/example-sara linkedin.com/in/example-two",
    "linkedin.com/in/example-sara\nhttps://example.test",
])
def test_everything_else_is_refused(typed):
    assert normalise_linkedin_url(typed) is None


@pytest.mark.parametrize("value", [None, 5, True, [], {}, ["linkedin.com/in/example-sara"]])
def test_non_text_is_refused(value):
    assert normalise_linkedin_url(value) is None


# ---- accept invitation (contract 3.3) --------------------------------------------------------------------------------

@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def invite(db_session):
    academy = Academy(name="Horizon Tutoring Academy")
    db_session.add(academy)
    db_session.flush()
    admin = User(academy_id=academy.id, email="admin@horizon.test", full_name="Sana Khan", role=Role.ACADEMY_ADMIN,
                 password_hash="x", email_verified=True)
    db_session.add(admin)
    db_session.flush()

    def make(role):
        token = f"token-{role.value}"
        db_session.add(Invitation(academy_id=academy.id, invited_by_id=admin.id, email=f"{role.value}@horizon.test",
                                  full_name="New Person", role=role, token_hash=hash_token(token),
                                  expires_at=utcnow() + timedelta(days=7)))
        db_session.commit()
        return token

    return make


def _accept(client, token, **extra):
    return client.post(f"/api/invitations/{token}/accept",
                       json={"password": "Secret123", "confirm_password": "Secret123", **extra})


@pytest.mark.parametrize("extra", [
    {}, {"linkedin_url": ""}, {"linkedin_url": None}, {"linkedin_url": 7},
    {"linkedin_url": "linkedin.com/company/example-co"}, {"linkedin_url": "http://linkedin.com/in/example-sara"},
])
def test_tutor_without_a_profile_is_refused_and_keeps_the_link(client, db_session, invite, outbox, extra):
    token = invite(Role.TUTOR)
    r = _accept(client, token, **extra)
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "validation_error"
    assert r.json()["error"]["fields"] == {"linkedin_url": LINKEDIN_MESSAGE}
    assert db_session.query(User).filter_by(email="tutor@horizon.test").count() == 0
    assert outbox.list_messages() == []
    assert client.get(f"/api/invitations/{token}").status_code == 200  # not used up
    assert _accept(client, token, linkedin_url="linkedin.com/in/example-sara").status_code == 201


def test_invited_tutor_is_active_with_the_normalised_profile(client, db_session, invite, outbox):
    token = invite(Role.TUTOR)
    assert _accept(client, token, linkedin_url=" pk.linkedin.com/in/example-sara/ ").status_code == 201
    user = db_session.query(User).filter_by(email="tutor@horizon.test").one()
    assert user.linkedin_url == STORED and user.status == UserStatus.ACTIVE
    code = outbox.latest(to="tutor@horizon.test", kind="otp")["meta"]["otp"]
    r = client.post("/api/otp/verify", json={"email": "tutor@horizon.test", "code": code})
    assert r.json()["redirect_to"] == "/teacher/dashboard"
    assert r.json()["user"]["academy_name"] == "Horizon Tutoring Academy"


def test_all_field_errors_come_together(client, invite, outbox):
    r = client.post(f"/api/invitations/{invite(Role.TUTOR)}/accept",
                    json={"password": "short", "confirm_password": "other"})
    assert set(r.json()["error"]["fields"]) == {"password", "confirm_password", "linkedin_url"}


@pytest.mark.parametrize("role", [Role.STUDENT, Role.PARENT, Role.ACADEMY_ADMIN])
@pytest.mark.parametrize("extra", [{}, {"linkedin_url": "not an address"}, {"linkedin_url": 7},
                                   {"linkedin_url": "linkedin.com/in/example-sara"}])
def test_other_roles_do_not_need_a_profile_and_it_is_ignored(client, db_session, invite, outbox, role, extra):
    assert _accept(client, invite(role), **extra).status_code == 201
    assert db_session.query(User).filter_by(email=f"{role.value}@horizon.test").one().linkedin_url is None


def test_swagger_examples_are_accepted_shapes():
    """The pre-filled bodies in /docs must pass validation (the sign-up one only needs a real academy code)."""
    from app.invites.schemas import InvitationCreate
    from app.signup.schemas import TutorSignup
    InvitationCreate(**InvitationCreate.model_config["json_schema_extra"]["examples"][0])
    example = TutorSignup.model_config["json_schema_extra"]["examples"][0]
    assert normalise_linkedin_url(example["linkedin_url"])
