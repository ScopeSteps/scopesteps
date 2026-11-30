"""The pending sign-in, carried by the browser in a signed cookie between login and callback.

Signed with HMAC-SHA256 so the browser cannot change where the sign-in returns to or swap in
another state. It is not encrypted: it holds only one-time values for this browser's own login,
in an HttpOnly cookie, as Authlib's own Starlette integration keeps them.
"""

import base64
import binascii
import hashlib
import hmac
import json
from datetime import UTC, datetime
from typing import cast

from scopesteps.identity.application.sign_in import PendingSignIn

# Keeps the signature tied to this use of the secret, should it ever sign anything else.
_CONTEXT = b"scopesteps.oidc.pending-sign-in.v1"
# Far above a real cookie (about 300 bytes); refuses a huge value before any work.
_MAX_COOKIE_CHARS = 2048


class LoginStateSigner:
    def __init__(self, secret: str) -> None:
        self._key = hashlib.sha256(_CONTEXT + secret.encode()).digest()

    def seal(self, pending: PendingSignIn) -> str:
        payload = json.dumps(
            {
                "state": pending.state,
                "nonce": pending.nonce,
                "verifier": pending.code_verifier,
                "next": pending.return_to,
                "exp": int(pending.expires_at.timestamp()),
            },
            separators=(",", ":"),
        ).encode()
        body = _encode(payload)
        return f"{body}.{_encode(self._sign(body))}"

    def open(self, value: str | None) -> PendingSignIn | None:
        """The pending sign-in, or None for a missing, malformed or tampered cookie. Expiry is
        the caller's to check, against its own clock."""
        if not value or len(value) > _MAX_COOKIE_CHARS or value.count(".") != 1:
            return None
        body, signature = value.split(".")
        try:
            if not hmac.compare_digest(_decode(signature), self._sign(body)):
                return None
            data: object = json.loads(_decode(body))
        except binascii.Error, ValueError:
            return None
        if not isinstance(data, dict):
            return None
        fields = cast(dict[str, object], data)
        state, nonce, verifier, return_to, expires = (
            fields.get(key) for key in ("state", "nonce", "verifier", "next", "exp")
        )
        if not (
            isinstance(state, str)
            and isinstance(nonce, str)
            and isinstance(verifier, str)
            and isinstance(return_to, str)
            and isinstance(expires, int)
        ):
            return None
        return PendingSignIn(
            state=state,
            nonce=nonce,
            code_verifier=verifier,
            return_to=return_to,
            expires_at=datetime.fromtimestamp(expires, UTC),
        )

    def _sign(self, body: str) -> bytes:
        return hmac.new(self._key, body.encode(), hashlib.sha256).digest()


def _encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
