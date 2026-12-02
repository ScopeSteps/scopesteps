"""The Authlib adapter against a provider simulated in-process: no network, a local signing key."""

import base64
import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from joserfc import jwt
from joserfc.jwk import OctKey, RSAKey

from scopesteps.identity.application.sign_in import AuthorizationRequest
from scopesteps.identity.domain.errors import SignInFailedError
from scopesteps.identity.infrastructure.oidc import AuthlibOidcProvider, OidcClientConfig

ISSUER = "https://sample-tenant.us.auth0.com/"
CLIENT_ID = "sample-client-id"
CLIENT_SECRET = "sample-client-secret-for-tests"  # noqa: S105 - synthetic
REDIRECT = "http://localhost:5173/api/v1/auth/callback"
SIGNED_OUT = "http://localhost:5173/signed-out"
NONCE = "nonce-from-the-pending-sign-in"
VERIFIER = "v" * 43
HINT = "a-previous-id-token"
SIGNING_KEY = RSAKey.generate_key(2048, parameters={"kid": "key-1"})
OTHER_KEY = RSAKey.generate_key(2048, parameters={"kid": "key-1"})
CONFIG = OidcClientConfig(
    issuer=ISSUER,
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    redirect_url=REDIRECT,
    post_logout_redirect_url=SIGNED_OUT,
)

Claims = dict[str, Any]


def _claims(**changes: Any) -> Claims:
    now = int(time.time())
    claims: Claims = {
        "iss": ISSUER,
        "sub": "auth0|sample-person",
        "aud": CLIENT_ID,
        "iat": now,
        "exp": now + 600,
        "nonce": NONCE,
        "email": "person@scopesteps.local",
        "email_verified": True,
        "name": "Sample Person",
    }
    claims.update(changes)
    return {key: value for key, value in claims.items() if value is not None}


def _signed(claims: Claims, key: RSAKey = SIGNING_KEY) -> str:
    return jwt.encode({"alg": "RS256", "kid": "key-1"}, claims, key)


@dataclass
class SimulatedProvider:
    """Answers discovery, the key set and the token endpoint, and keeps what it was sent."""

    id_token: str = ""
    discovered_issuer: str = ISSUER
    token_status: int = 200
    token_requests: list[httpx.Request] = field(default_factory=list[httpx.Request])

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": self.discovered_issuer,
                    "authorization_endpoint": f"{ISSUER}authorize",
                    "token_endpoint": f"{ISSUER}oauth/token",
                    "jwks_uri": f"{ISSUER}.well-known/jwks.json",
                    "end_session_endpoint": f"{ISSUER}oidc/logout",
                },
            )
        if path == "/.well-known/jwks.json":
            return httpx.Response(200, json={"keys": [SIGNING_KEY.as_dict(private=False)]})
        if path == "/oauth/token":
            self.token_requests.append(request)
            if self.token_status != 200:
                return httpx.Response(self.token_status, json={"error": "invalid_grant"})
            return httpx.Response(
                200,
                json={"access_token": "opaque", "id_token": self.id_token, "token_type": "Bearer"},
            )
        return httpx.Response(404)


def _adapter(simulated: SimulatedProvider) -> AuthlibOidcProvider:
    return AuthlibOidcProvider(
        CONFIG, httpx.Client(transport=httpx.MockTransport(simulated.handle))
    )


def _query(url: str) -> dict[str, str]:
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


@pytest.mark.parametrize("sign_up", [False, True])
def test_the_authorization_url_asks_for_a_code_with_pkce_state_and_nonce(sign_up: bool) -> None:
    adapter = _adapter(SimulatedProvider())

    url = adapter.authorization_url(
        AuthorizationRequest(state="state-1", nonce=NONCE, code_verifier=VERIFIER, sign_up=sign_up)
    )

    assert url.startswith(f"{ISSUER}authorize?")
    query = _query(url)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=")
    assert query == {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT,
        "scope": "openid email profile",
        "state": "state-1",
        "nonce": NONCE,
        "code_challenge": challenge.decode(),
        "code_challenge_method": "S256",
        **({"screen_hint": "signup"} if sign_up else {}),
    }
    assert CLIENT_SECRET not in url


def test_finish_exchanges_the_code_with_the_verifier_and_reads_the_verified_identity() -> None:
    token = _signed(_claims())
    simulated = SimulatedProvider(id_token=token)

    signed_in = _adapter(simulated).finish(code="code-1", code_verifier=VERIFIER, nonce=NONCE)

    assert signed_in.id_token == token
    identity = signed_in.identity
    assert (identity.subject.issuer, identity.subject.subject) == (ISSUER, "auth0|sample-person")
    assert identity.email == "person@scopesteps.local"
    assert identity.email_verified is True
    assert identity.name == "Sample Person"
    (sent,) = simulated.token_requests
    form = parse_qs(sent.content.decode())
    assert form["code_verifier"] == [VERIFIER]
    assert form["redirect_uri"] == [REDIRECT]
    assert CLIENT_SECRET not in sent.content.decode(), "the secret goes in the Basic header"
    assert sent.headers["authorization"].startswith("Basic ")


@pytest.mark.parametrize("claimed", ["true", None, False])
def test_only_a_json_true_counts_as_a_verified_email(claimed: object) -> None:
    simulated = SimulatedProvider(id_token=_signed(_claims(email_verified=claimed)))

    signed_in = _adapter(simulated).finish(code="code-1", code_verifier=VERIFIER, nonce=NONCE)

    assert signed_in.identity.email_verified is False


def _hs256_with_the_client_secret() -> str:
    key = OctKey.import_key(CLIENT_SECRET.encode())
    return jwt.encode({"alg": "HS256", "kid": "key-1"}, _claims(), key, algorithms=["HS256"])


REFUSED_TOKENS: dict[str, Callable[[], str]] = {
    "another nonce": lambda: _signed(_claims(nonce="replayed-nonce")),
    "no nonce": lambda: _signed(_claims(nonce=None)),
    "another audience": lambda: _signed(_claims(aud="another-client")),
    "another issuer": lambda: _signed(_claims(iss="https://evil.example/")),
    "expired": lambda: _signed(_claims(exp=int(time.time()) - 3600, iat=int(time.time()) - 7200)),
    "signed by another key": lambda: _signed(_claims(), OTHER_KEY),
    "HMAC with the client secret": _hs256_with_the_client_secret,
    "no subject": lambda: _signed(_claims(sub=None)),
    "not a token": lambda: "not-a-jwt",
}


@pytest.mark.parametrize("make_token", REFUSED_TOKENS.values(), ids=REFUSED_TOKENS.keys())
def test_an_id_token_that_fails_a_check_is_refused(make_token: Callable[[], str]) -> None:
    simulated = SimulatedProvider(id_token=make_token())

    with pytest.raises(SignInFailedError):
        _adapter(simulated).finish(code="code-1", code_verifier=VERIFIER, nonce=NONCE)


def test_a_refused_code_and_a_discovery_naming_another_issuer_fail_the_sign_in() -> None:
    refused = SimulatedProvider(id_token=_signed(_claims()), token_status=400)
    impostor = SimulatedProvider(discovered_issuer="https://evil.example/")

    with pytest.raises(SignInFailedError):
        _adapter(refused).finish(code="code-1", code_verifier=VERIFIER, nonce=NONCE)
    with pytest.raises(SignInFailedError):
        _adapter(impostor).authorization_url(
            AuthorizationRequest(state="s", nonce=NONCE, code_verifier=VERIFIER, sign_up=False)
        )


def test_the_end_session_url_carries_the_hint_the_return_address_and_the_state() -> None:
    adapter = _adapter(SimulatedProvider())

    hinted = adapter.end_session_url(id_token_hint=HINT, state="logout-state")
    unhinted = adapter.end_session_url(id_token_hint=None, state="logout-state")

    assert hinted.startswith(f"{ISSUER}oidc/logout?")
    assert _query(hinted) == {
        "client_id": CLIENT_ID,
        "post_logout_redirect_uri": SIGNED_OUT,
        "state": "logout-state",
        "id_token_hint": HINT,
    }
    assert "id_token_hint" not in _query(unhinted)
