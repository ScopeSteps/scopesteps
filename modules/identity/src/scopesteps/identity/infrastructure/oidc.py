"""The OpenID Connect provider adapter: Auth0 by default, any conformant provider by settings.

Authlib computes the PKCE challenge and checks the ID token's claims; joserfc, Authlib's JOSE
library, checks its signature. The three HTTP calls (discovery, keys, token) go through httpx, so
tests can answer them without the network.
"""

import json
import logging
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast
from urllib.parse import urlencode

import httpx
from authlib.oauth2.rfc7636 import (  # pyright: ignore[reportMissingTypeStubs]
    create_s256_code_challenge,  # pyright: ignore[reportUnknownVariableType]
)
from authlib.oidc.core import CodeIDToken  # pyright: ignore[reportMissingTypeStubs]
from joserfc import jwt
from joserfc.errors import InvalidKeyIdError, JoseError
from joserfc.jwk import KeySet

from scopesteps.identity.application.sign_in import (
    AuthorizationRequest,
    ProviderIdentity,
    ProviderSignIn,
    ProviderSubject,
)
from scopesteps.identity.domain.errors import SignInFailedError

logger = logging.getLogger(__name__)

# The decided signing algorithm (ADR 0033). Accepting only it stops a token signed with `none` or
# with the client secret as an HMAC key.
SIGNING_ALGORITHMS = ["RS256"]
# Tolerated clock difference between this server and the provider when checking `exp` and `iat`.
CLOCK_LEEWAY_SECONDS = 60
HTTP_TIMEOUT_SECONDS = 10.0
# Keys rotate rarely; an unknown key id fetches them again at once, whatever this says.
KEYS_REFRESH_SECONDS = 24 * 60 * 60
SCOPES = "openid email profile"


@dataclass(frozen=True)
class OidcClientConfig:
    issuer: str
    """Exactly as the provider names itself, e.g. `https://<tenant>.us.auth0.com/`."""
    client_id: str
    client_secret: str
    redirect_url: str
    post_logout_redirect_url: str


@dataclass(frozen=True)
class _Metadata:
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    end_session_endpoint: str | None


class AuthlibOidcProvider:
    """`IdentityProvider` over a provider's discovery document.

    Discovery is read at the first sign-in, not at start-up, so the API starts while the provider
    is unreachable. The document and the keys are cached for the process.
    """

    def __init__(self, config: OidcClientConfig, http: httpx.Client | None = None) -> None:
        self._config = config
        self._http = http or httpx.Client(timeout=HTTP_TIMEOUT_SECONDS)
        self._lock = threading.Lock()
        self._metadata: _Metadata | None = None
        self._keys: KeySet | None = None
        self._keys_fetched_at = 0.0

    def authorization_url(self, request: AuthorizationRequest) -> str:
        params = {
            "response_type": "code",
            "client_id": self._config.client_id,
            "redirect_uri": self._config.redirect_url,
            "scope": SCOPES,
            "state": request.state,
            "nonce": request.nonce,
            "code_challenge": cast(str, create_s256_code_challenge(request.code_verifier)),
            "code_challenge_method": "S256",
        }
        if request.sign_up:
            # Auth0's New Universal Login opens its sign-up screen; other providers ignore it.
            params["screen_hint"] = "signup"
        return _with_query(self._metadata_or_fail().authorization_endpoint, params)

    def finish(self, *, code: str, code_verifier: str, nonce: str) -> ProviderSignIn:
        tokens = self._exchange(code, code_verifier)
        id_token = tokens.get("id_token")
        access_token = tokens.get("access_token")
        if not isinstance(id_token, str):
            raise SignInFailedError("token response has no ID token")
        claims = self.verify_id_token(
            id_token,
            nonce=nonce,
            access_token=access_token if isinstance(access_token, str) else None,
        )
        return ProviderSignIn(identity=_identity(claims), id_token=id_token)

    def end_session_url(self, *, id_token_hint: str | None, state: str) -> str:
        endpoint = self._metadata_or_fail().end_session_endpoint
        if endpoint is None:
            raise SignInFailedError("the provider publishes no end_session_endpoint")
        params = {
            "client_id": self._config.client_id,
            "post_logout_redirect_uri": self._config.post_logout_redirect_url,
            "state": state,
        }
        if id_token_hint is not None:
            params["id_token_hint"] = id_token_hint
        return _with_query(endpoint, params)

    def verify_id_token(
        self, id_token: str, *, nonce: str, access_token: str | None, now: float | None = None
    ) -> Mapping[str, object]:
        """The token's claims once its signature, issuer, audience, expiry and nonce check out."""
        try:
            try:
                decoded = jwt.decode(id_token, self._key_set(), algorithms=SIGNING_ALGORITHMS)
            except InvalidKeyIdError:
                decoded = jwt.decode(
                    id_token, self._key_set(refresh=True), algorithms=SIGNING_ALGORITHMS
                )
            params: dict[str, object] = {"nonce": nonce, "client_id": self._config.client_id}
            if access_token is not None:
                params["access_token"] = access_token
            checked = CodeIDToken(
                decoded.claims,
                decoded.header,
                {
                    "iss": {"essential": True, "value": self._config.issuer},
                    "aud": {"essential": True, "value": self._config.client_id},
                    "nonce": {"essential": True},
                },
                params,
            )
            # Authlib ships no type information for this method.
            checked.validate(now=now, leeway=CLOCK_LEEWAY_SECONDS)  # pyright: ignore[reportUnknownMemberType]
        except (JoseError, ValueError) as error:
            raise SignInFailedError(f"ID token refused: {type(error).__name__}") from error
        return cast(Mapping[str, object], decoded.claims)

    def _exchange(self, code: str, code_verifier: str) -> Mapping[str, object]:
        response = self._request(
            "POST",
            self._metadata_or_fail().token_endpoint,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self._config.redirect_url,
                "code_verifier": code_verifier,
            },
            auth=(self._config.client_id, self._config.client_secret),
        )
        return _json_object(response, "token response")

    def _metadata_or_fail(self) -> _Metadata:
        with self._lock:
            if self._metadata is None:
                self._metadata = self._discover()
            return self._metadata

    def _discover(self) -> _Metadata:
        url = f"{self._config.issuer.rstrip('/')}/.well-known/openid-configuration"
        document = _json_object(self._request("GET", url), "discovery document")
        if document.get("issuer") != self._config.issuer:
            # The ID tokens' `iss` is checked against the configured issuer, so a mismatch here
            # would refuse every sign-in; say so plainly instead.
            raise SignInFailedError("the discovery document names another issuer")
        try:
            return _Metadata(
                authorization_endpoint=_text(document, "authorization_endpoint"),
                token_endpoint=_text(document, "token_endpoint"),
                jwks_uri=_text(document, "jwks_uri"),
                end_session_endpoint=_optional_text(document, "end_session_endpoint"),
            )
        except KeyError as error:
            raise SignInFailedError(f"discovery document lacks {error}") from error

    def _key_set(self, *, refresh: bool = False) -> KeySet:
        with self._lock:
            stale = time.monotonic() - self._keys_fetched_at > KEYS_REFRESH_SECONDS
            if self._keys is None or refresh or stale:
                if self._metadata is None:
                    self._metadata = self._discover()
                metadata = self._metadata
                document = _json_object(self._request("GET", metadata.jwks_uri), "key set")
                self._keys = KeySet.import_key_set(cast(Any, document))
                self._keys_fetched_at = time.monotonic()
            return self._keys

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._http.request(method, url, **kwargs)
        except httpx.HTTPError as error:
            raise SignInFailedError(f"provider unreachable: {type(error).__name__}") from error
        if response.is_error:
            # The body of a refused token request names the OAuth error, never a secret.
            logger.warning(
                "Identity provider refused a request",
                extra={"status": response.status_code, "url": url},
            )
            raise SignInFailedError(f"provider answered HTTP {response.status_code}")
        return response


def _identity(claims: Mapping[str, object]) -> ProviderIdentity:
    issuer, subject = claims.get("iss"), claims.get("sub")
    if not isinstance(issuer, str) or not isinstance(subject, str) or not subject:
        raise SignInFailedError("ID token lacks iss or sub")
    email = claims.get("email")
    name = claims.get("name")
    return ProviderIdentity(
        subject=ProviderSubject(issuer=issuer, subject=subject),
        email=email if isinstance(email, str) else None,
        # Only a JSON true counts: a missing claim or a string "true" is not a verification.
        email_verified=claims.get("email_verified") is True,
        name=name if isinstance(name, str) else None,
    )


def _with_query(endpoint: str, params: Mapping[str, str]) -> str:
    separator = "&" if "?" in endpoint else "?"
    return f"{endpoint}{separator}{urlencode(params)}"


def _json_object(response: httpx.Response, what: str) -> Mapping[str, object]:
    try:
        body: object = response.json()
    except json.JSONDecodeError as error:
        raise SignInFailedError(f"{what} is not JSON") from error
    if not isinstance(body, dict):
        raise SignInFailedError(f"{what} is not a JSON object")
    return cast(Mapping[str, object], body)


def _text(document: Mapping[str, object], key: str) -> str:
    value = document.get(key)
    if not isinstance(value, str) or not value:
        raise KeyError(key)
    return value


def _optional_text(document: Mapping[str, object], key: str) -> str | None:
    value = document.get(key)
    return value if isinstance(value, str) and value else None
