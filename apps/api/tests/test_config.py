import logging
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from scopesteps.api.main import email_sender
from scopesteps.api.settings import Settings
from scopesteps.identity.infrastructure.email import NullEmailSender, SmtpEmailSender
from scopesteps.kernel.email import EmailMessage

ClientFactory = Callable[..., TestClient]
INVITE_LINK = "https://app.scopesteps.test/invite/a-synthetic-token"


@pytest.mark.parametrize("email_enabled", [True, False])
def test_config_tells_anyone_whether_email_is_on(
    migrated_database_url: str, make_client: ClientFactory, email_enabled: bool
) -> None:
    client = make_client(migrated_database_url, auth_mode="session", email_enabled=email_enabled)

    response = client.get("/api/v1/config")

    assert response.status_code == 200, "no session needed"
    assert response.json() == {"auth_mode": "session", "email_enabled": email_enabled}


def test_email_is_off_unless_a_setting_turns_it_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EMAIL_ENABLED", raising=False)

    settings = Settings.model_validate({"model_profile": "fake", "app_env": "test"})

    assert settings.email_enabled is False


@pytest.mark.parametrize(
    ("email_enabled", "sender_type"),
    [(True, SmtpEmailSender), (False, NullEmailSender)],
)
def test_the_email_switch_chooses_the_sender(email_enabled: bool, sender_type: type) -> None:
    settings = Settings.model_validate(
        {"model_profile": "fake", "app_env": "test", "email_enabled": email_enabled}
    )

    assert isinstance(email_sender(settings), sender_type)


def test_the_null_sender_sends_nothing_and_logs_no_address_or_link(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    message = EmailMessage(
        to="someone@example.test", subject="You are invited", text=INVITE_LINK, html=INVITE_LINK
    )

    NullEmailSender().send(message)

    assert caplog.records
    logged = " ".join(str(vars(record)) for record in caplog.records)
    assert "someone@example.test" not in logged
    assert INVITE_LINK not in logged
