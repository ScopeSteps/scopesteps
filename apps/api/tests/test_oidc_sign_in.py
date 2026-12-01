"""Sign-in and sign-out through the OpenID Connect provider (`AUTH_MODE=oidc`, ADR 0034).

The provider is a fake behind the `IdentityProvider` port: no network, no real tenant. What the
Authlib adapter checks in an ID token is tested in `modules/identity/tests/test_oidc_provider.py`.
"""

import secrets
from collections.abc import Callable
from datetime import timedelta
from typing import Any, cast
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from argon2 import PasswordHasher
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select, update

from scopesteps.api.seed import DEMO_PROJECT_ID, LOCAL_REVIEWER_ID, SEED_ACCOUNTS
from scopesteps.identity.application.sign_in import (
    AuthorizationRequest,
    ProviderIdentity,
    ProviderSignIn,
    ProviderSubject,
)
from scopesteps.identity.client import Role
from scopesteps.identity.domain.errors import SignInFailedError
from scopesteps.identity.domain.tokens import hash_link_token
from scopesteps.identity.http.oidc import OidcSignIn
from scopesteps.identity.infrastructure.login_state import LoginStateSigner
from scopesteps.identity.infrastructure.orm import InvitationRecord, SessionRecord, UserRecord
from scopesteps.identity.infrastructure.passwords import Argon2PasswordHasher
from scopesteps.infrastructure.database import (
    create_database_engine,
    create_session_factory,
    utc_now,
)
from scopesteps.kernel.ids import new_id

ClientFactory = Callable[..., TestClient]

ISSUER = "https://sample-tenant.us.auth0.com/"
LOGIN = "/api/v1/auth/login"
CALLBACK = "/api/v1/auth/callback"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/me"
SESSION_COOKIE = "scopesteps_session"
STATE_COOKIE = "scopesteps_sign_in"
ID_TOKEN = "sample.id-token.from-the-fake-provider"  # noqa: S105 - synthetic
GOOD_CODE = "good-code"
EDITOR = SEED_ACCOUNTS[1].email
NEWCOMER = "newcomer@scopesteps.local"
WEB_ORIGIN = "http://localhost:5173"
OIDC_SETTINGS: dict[str, object] = {
    "auth_mode": "oidc",
    "oidc_issuer": ISSUER,
    "oidc_client_id": "sample-client-id",
    "oidc_client_secret": "sample-client-secret",
    "oidc_redirect_url": f"{WEB_ORIGIN}{CALLBACK}",
    "oidc_state_secret": "s" * 32,
}


class FakeProvider:
    """Says the person is `identity` once given the code, verifier and nonce it handed out."""

    def __init__(self) -> None:
        self.identity = _identity(EDITOR, subject="auth0|editor")
        self.requests: list[AuthorizationRequest] = []

    def authorization_url(self, request: AuthorizationRequest) -> str:
        self.requests.append(request)
        return f"{ISSUER}authorize?{urlencode({'state': request.state})}"

    def finish(self, *, code: str, code_verifier: str, nonce: str) -> ProviderSignIn:
        issued = self.requests[-1]
        if code != GOOD_CODE or code_verifier != issued.code_verifier or nonce != issued.nonce:
            raise SignInFailedError("code, verifier or nonce does not match")
        return ProviderSignIn(identity=self.identity, id_token=ID_TOKEN)

    def end_session_url(self, *, id_token_hint: str | None, state: str) -> str:
        query = {"post_logout_redirect_uri": f"{WEB_ORIGIN}/signed-out", "state": state}
        if id_token_hint is not None:
            query["id_token_hint"] = id_token_hint
        return f"{ISSUER}oidc/logout?{urlencode(query)}"


def _identity(email: str, *, subject: str, verified: bool = True) -> ProviderIdentity:
    return ProviderIdentity(
        subject=ProviderSubject(issuer=ISSUER, subject=subject),
        email=email,
        email_verified=verified,
        name="Sample Person",
    )


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def browser(
    seeded_database_url: str, make_client: ClientFactory, provider: FakeProvider
) -> TestClient:
    client = make_client(seeded_database_url, **OIDC_SETTINGS)
    client.follow_redirects = False
    state = cast(FastAPI, client.app).state
    real: OidcSignIn = state.oidc
    state.oidc = OidcSignIn(provider=provider, signer=real.signer, secure=real.secure)
    return client


def _rows(database_url: str, statement: Any) -> list[Any]:
    engine = create_database_engine(database_url)
    with create_session_factory(engine)() as session:
        rows = list(session.execute(statement).all())
    engine.dispose()
    return rows


def _invite(database_url: str, email: str = NEWCOMER) -> str:
    """An open invitation to the demo project, as an approver would make it; returns its token."""
    raw = secrets.token_urlsafe(32)
    engine = create_database_engine(database_url)
    with create_session_factory(engine)() as session:
        now = utc_now()
        session.add(
            InvitationRecord(
                id=new_id(),
                project_id=DEMO_PROJECT_ID,
                email=email,
                role=Role.EDITOR,
                invited_by=LOCAL_REVIEWER_ID,
                token_hash=hash_link_token(raw),
                expires_at=now + timedelta(days=7),
                created_at=now,
            )
        )
        session.commit()
    engine.dispose()
    return raw


def _log_in(browser: TestClient, **params: str) -> Response:
    return browser.get(LOGIN, params=params)


def _come_back(browser: TestClient, login: Response, **overrides: str) -> Response:
    state = parse_qs(urlsplit(login.headers["location"]).query)["state"][0]
    params = {"state": state, "code": GOOD_CODE, **overrides}
    return browser.get(CALLBACK, params=params)


def _problem(response: Response) -> dict[str, str]:
    assert response.status_code == 303
    location = urlsplit(response.headers["location"])
    assert location.path == "/sign-in-problem"
    return {key: values[0] for key, values in parse_qs(location.query).items()}


def test_login_sends_the_browser_to_the_provider_with_a_short_lived_signed_cookie(
    browser: TestClient, provider: FakeProvider
) -> None:
    response = _log_in(browser, next="/projects/p1/chat")

    assert response.status_code == 303
    assert response.headers["location"].startswith(f"{ISSUER}authorize?")
    assert response.headers["cache-control"] == "no-store"
    (request,) = provider.requests
    assert request.sign_up is False
    cookie = response.headers["set-cookie"]
    name, attributes = cookie.split(";", 1)
    assert name.startswith(f"{STATE_COOKIE}=")
    assert {part.strip().lower() for part in attributes.split(";")} == {
        "httponly",
        "samesite=lax",
        "path=/",
        "max-age=900",
    }
    assert request.code_verifier not in response.headers["location"]


def test_the_callback_links_the_verified_email_starts_a_session_and_returns(
    browser: TestClient, seeded_database_url: str
) -> None:
    login = _log_in(browser, next="/projects/p1/chat?tab=1")

    response = _come_back(browser, login)

    assert response.status_code == 303
    assert response.headers["location"] == "/projects/p1/chat?tab=1"
    assert response.headers["cache-control"] == "no-store"
    set_cookies = response.headers.get_list("set-cookie")
    assert any(c.startswith(f"{SESSION_COOKIE}=") and "HttpOnly" in c for c in set_cookies)
    assert any(c.startswith(f'{STATE_COOKIE}=""') for c in set_cookies), "pending sign-in gone"
    assert ID_TOKEN not in str(response.headers)
    me = browser.get(ME)
    assert me.status_code == 200
    assert me.json()["email"] == EDITOR
    assert ID_TOKEN not in me.text
    ((issuer, subject),) = _rows(
        seeded_database_url,
        select(UserRecord.idp_issuer, UserRecord.idp_subject).where(UserRecord.email == EDITOR),
    )
    assert (issuer, subject) == (ISSUER, "auth0|editor")
    assert _rows(seeded_database_url, select(SessionRecord.idp_id_token)) == [(ID_TOKEN,)]


def test_an_invited_person_signs_up_at_the_provider_then_joins(
    browser: TestClient, provider: FakeProvider, seeded_database_url: str
) -> None:
    token = _invite(seeded_database_url)
    provider.identity = _identity(NEWCOMER, subject="auth0|newcomer")
    login = _log_in(browser, next=f"/invite/{token}", screen="signup")

    response = _come_back(browser, login)
    joined = browser.post(f"/api/v1/invitations/{token}/accept")

    assert provider.requests[-1].sign_up is True
    assert response.headers["location"] == f"/invite/{token}"
    assert joined.status_code == 200
    assert joined.json()["project_id"] == str(DEMO_PROJECT_ID)
    assert joined.json()["user"]["email"] == NEWCOMER


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"identity": (NEWCOMER, "auth0|stranger", True)}, "NOT_INVITED"),
        ({"invite": True, "identity": (NEWCOMER, "auth0|newcomer", False)}, "EMAIL_NOT_VERIFIED"),
        ({"callback": {"state": "forged"}}, "SIGN_IN_FAILED"),
        ({"callback": {"code": "stolen-code"}}, "SIGN_IN_FAILED"),
        ({"callback": {"error": "access_denied"}}, "SIGN_IN_FAILED"),
        ({"no_cookie": True}, "SIGN_IN_FAILED"),
        ({"tampered_cookie": True}, "SIGN_IN_FAILED"),
    ],
    ids=[
        "unknown person without an invitation",
        "invited person whose email is not verified",
        "another state",
        "a code the provider refuses",
        "the provider refused",
        "no pending sign-in cookie",
        "a tampered pending sign-in cookie",
    ],
)
def test_a_refused_callback_opens_the_problem_page_without_a_session(
    browser: TestClient,
    provider: FakeProvider,
    seeded_database_url: str,
    change: dict[str, Any],
    code: str,
) -> None:
    if change.get("invite"):
        _invite(seeded_database_url)
    if "identity" in change:
        email, subject, verified = change["identity"]
        provider.identity = _identity(email, subject=subject, verified=verified)
    users_before = _rows(seeded_database_url, select(UserRecord.id))
    login = _log_in(browser, next="/projects/p1/chat")
    if change.get("no_cookie"):
        browser.cookies.clear()
    if change.get("tampered_cookie"):
        sealed = browser.cookies[STATE_COOKIE]
        browser.cookies.clear()
        browser.cookies.set(STATE_COOKIE, sealed[:-3] + "AAA")

    response = _come_back(browser, login, **change.get("callback", {}))

    expected = {"reason": code}
    if not change.get("no_cookie") and not change.get("tampered_cookie"):
        expected["next"] = "/projects/p1/chat"
    assert _problem(response) == expected
    assert not any(
        c.startswith(f"{SESSION_COOKIE}=") for c in response.headers.get_list("set-cookie")
    )
    assert browser.get(ME).status_code == 401
    assert _rows(seeded_database_url, select(UserRecord.id)) == users_before
    assert _rows(seeded_database_url, select(SessionRecord.id)) == []


def _set_account(database_url: str, email: str, **values: object) -> None:
    engine = create_database_engine(database_url)
    with create_session_factory(engine)() as session:
        session.execute(update(UserRecord).where(UserRecord.email == email).values(**values))
        session.commit()
    engine.dispose()


@pytest.mark.parametrize(
    ("verified", "expected_name"),
    [(False, "Sample Person"), (True, "Sample Editor")],
    ids=["unconfirmed: password and name reset", "confirmed: password dropped"],
)
def test_linking_an_account_by_email_leaves_no_password_on_it(
    browser: TestClient, seeded_database_url: str, verified: bool, expected_name: str
) -> None:
    hasher = Argon2PasswordHasher(PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))
    _set_account(
        seeded_database_url,
        EDITOR,
        display_name="Sample Editor",
        password_hash=hasher.hash("password-a-squatter-chose"),
        email_verified_at=utc_now() if verified else None,
    )

    response = _come_back(browser, _log_in(browser))

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    ((name, password_hash, verified_at),) = _rows(
        seeded_database_url,
        select(
            UserRecord.display_name, UserRecord.password_hash, UserRecord.email_verified_at
        ).where(UserRecord.email == EDITOR),
    )
    assert password_hash is None
    assert name == expected_name
    assert verified_at is not None


@pytest.mark.parametrize(
    "unsafe", ["//evil.example/x", "https://evil.example/", "/\\evil.example", "/api/v1/me"]
)
def test_an_unsafe_next_is_never_followed(browser: TestClient, unsafe: str) -> None:
    login = _log_in(browser, next=unsafe)

    response = _come_back(browser, login)

    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_logout_ends_the_session_and_returns_the_providers_sign_out_with_the_hint(
    browser: TestClient,
) -> None:
    _come_back(browser, _log_in(browser))

    response = browser.post(LOGOUT, headers={"Origin": WEB_ORIGIN})

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    logout_url: str = response.json()["logout_url"]
    url = urlsplit(logout_url)
    query = {key: values[0] for key, values in parse_qs(url.query).items()}
    assert f"{url.scheme}://{url.netloc}{url.path}" == f"{ISSUER}oidc/logout"
    assert query["id_token_hint"] == ID_TOKEN
    assert query["post_logout_redirect_uri"] == f"{WEB_ORIGIN}/signed-out"
    assert len(query["state"]) >= 43
    assert any(
        c.startswith(f'{SESSION_COOKIE}=""') for c in response.headers.get_list("set-cookie")
    )
    assert browser.get(ME).status_code == 401
    again = browser.post(LOGOUT, headers={"Origin": WEB_ORIGIN})
    assert again.status_code == 200
    assert "id_token_hint" not in again.json()["logout_url"], "no session, no hint"


def test_logout_from_another_site_is_refused(browser: TestClient) -> None:
    _come_back(browser, _log_in(browser))

    response = browser.post(LOGOUT, headers={"Origin": "https://other-site.example"})

    assert response.status_code == 403
    assert browser.get(ME).status_code == 200


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("post", "/api/v1/auth/sign-in", {"email": EDITOR, "password": "x" * 16}),
        (
            "post",
            "/api/v1/auth/sign-up",
            {"display_name": "N", "email": NEWCOMER, "password": "x" * 16},
        ),
        ("post", "/api/v1/auth/verify-email", {"token": "t"}),
        ("post", "/api/v1/auth/resend-verification", {"email": NEWCOMER}),
        (
            "post",
            "/api/v1/invitations/some-token/sign-up",
            {"display_name": "N", "password": "x" * 16},
        ),
    ],
)
def test_password_routes_are_off_while_the_provider_signs_people_in(
    browser: TestClient, method: str, path: str, body: dict[str, str]
) -> None:
    response = browser.request(method, path, json=body)

    assert response.status_code == 503
    assert response.json()["code"] == "SIGN_IN_DISABLED"


@pytest.mark.parametrize("auth_mode", ["session", "local"])
def test_the_provider_routes_are_off_in_the_other_modes(
    seeded_database_url: str, make_client: ClientFactory, auth_mode: str
) -> None:
    client = make_client(seeded_database_url, auth_mode=auth_mode)
    client.follow_redirects = False

    for response in (
        client.get(LOGIN),
        client.get(CALLBACK, params={"state": "s", "code": "c"}),
        client.post(LOGOUT, headers={"Origin": WEB_ORIGIN}),
    ):
        assert response.status_code == 503
        assert response.json()["code"] == "SIGN_IN_DISABLED"


@pytest.mark.parametrize("auth_mode", ["session", "local", "oidc"])
def test_config_tells_the_web_app_how_people_sign_in(
    seeded_database_url: str, make_client: ClientFactory, auth_mode: str
) -> None:
    settings = OIDC_SETTINGS if auth_mode == "oidc" else {"auth_mode": auth_mode}
    client = make_client(seeded_database_url, **settings)

    response = client.get("/api/v1/config")

    assert response.status_code == 200
    assert response.json()["auth_mode"] == auth_mode


def test_the_real_adapter_is_wired_from_the_settings(
    seeded_database_url: str, make_client: ClientFactory
) -> None:
    client = make_client(seeded_database_url, **OIDC_SETTINGS)

    oidc: object = cast(FastAPI, client.app).state.oidc

    assert isinstance(oidc, OidcSignIn)
    assert isinstance(oidc.signer, LoginStateSigner)
    assert oidc.state_cookie == STATE_COOKIE, "plain HTTP locally, so no __Host- prefix"
