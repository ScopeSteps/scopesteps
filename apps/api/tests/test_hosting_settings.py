import pytest

from scopesteps.api.settings import Settings


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgres://u:p@db.internal:5432/app", "postgresql+psycopg://u:p@db.internal:5432/app"),
        ("postgresql://u:p@db.internal/app", "postgresql+psycopg://u:p@db.internal/app"),
        ("postgresql+psycopg://u:p@db.internal/app", "postgresql+psycopg://u:p@db.internal/app"),
        ("sqlite:///var/scopesteps.db", "sqlite:///var/scopesteps.db"),
    ],
)
def test_database_url_uses_the_psycopg_driver(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: str
) -> None:
    monkeypatch.setenv("DATABASE_URL", raw)

    assert Settings().database_url == expected


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        ({}, 8000),
        ({"API_PORT": "8100"}, 8100),
        ({"PORT": "10000"}, 10000),
        ({"API_PORT": "8100", "PORT": "10000"}, 10000),
    ],
)
def test_the_host_assigned_port_replaces_api_port(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str], expected: int
) -> None:
    for name in ("API_PORT", "PORT"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)

    assert Settings().listen_port == expected


def test_a_host_assigned_port_keeps_the_configured_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORT", "10000")

    settings = Settings.model_validate(
        {"auth_mode": "local", "app_env": "local", "api_host": "127.0.0.1"}
    )

    assert (settings.api_host, settings.listen_port) == ("127.0.0.1", 10000)


def test_hosting_settings_change_nothing_while_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("PORT", "FORWARDED_ALLOW_IPS", "CLIENT_IP_HEADER", "WEB_DIST_DIR"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings()

    assert (
        settings.port,
        settings.forwarded_allow_ips,
        settings.client_ip_header,
        settings.web_dist_dir,
    ) == (None, "127.0.0.1", None, None)
