from dataclasses import dataclass
from urllib.parse import urlencode

from fastapi import Request, Response

from scopesteps.identity.application.sign_in import (
    PENDING_SIGN_IN_LIFETIME,
    IdentityProvider,
    PendingSignIn,
)
from scopesteps.identity.domain.errors import SignInDisabledError
from scopesteps.identity.infrastructure.login_state import LoginStateSigner

# The web app's pages a sign-in through the provider ends on when it cannot complete.
SIGN_IN_PROBLEM_PATH = "/sign-in-problem"
SIGNED_OUT_PATH = "/signed-out"


@dataclass(frozen=True)
class OidcSignIn:
    """Sign-in through an OpenID Connect provider (`AUTH_MODE=oidc`, ADR 0034). Sessions and
    their cookie stay as `SessionAuth` sets them."""

    provider: IdentityProvider
    signer: LoginStateSigner
    secure: bool
    # Normalised emails that may sign up without an invitation (`OIDC_SIGN_UP_ALLOWED_EMAILS`).
    sign_up_allowed: frozenset[str] = frozenset()

    @property
    def state_cookie(self) -> str:
        # `__Host-` for the same reason as the session cookie (see `session_cookie`).
        return "__Host-scopesteps_sign_in" if self.secure else "scopesteps_sign_in"

    def remember(self, response: Response, pending: PendingSignIn) -> None:
        # Lax, so the browser sends it on the provider's top-level redirect back to the callback.
        response.set_cookie(
            self.state_cookie,
            self.signer.seal(pending),
            max_age=int(PENDING_SIGN_IN_LIFETIME.total_seconds()),
            path="/",
            secure=self.secure,
            httponly=True,
            samesite="lax",
        )

    def recall(self, request: Request) -> PendingSignIn | None:
        return self.signer.open(request.cookies.get(self.state_cookie))

    def forget(self, response: Response) -> None:
        response.delete_cookie(
            self.state_cookie, path="/", secure=self.secure, httponly=True, samesite="lax"
        )


def oidc_sign_in(request: Request) -> OidcSignIn:
    """The provider sign-in, or `503 SIGN_IN_DISABLED` when the server uses another mode."""
    oidc: OidcSignIn | None = getattr(request.app.state, "oidc", None)
    if oidc is None:
        raise SignInDisabledError
    return oidc


def refuse_passwords_under_oidc(request: Request) -> None:
    """Password sign-in, sign-up and confirmation links would bypass the provider and its
    invitation gate, so they are off while it is in use."""
    if getattr(request.app.state, "oidc", None) is not None:
        raise SignInDisabledError


def sign_in_problem_path(code: str, return_to: str) -> str:
    query = {"reason": code}
    if return_to != "/":
        query["next"] = return_to
    return f"{SIGN_IN_PROBLEM_PATH}?{urlencode(query)}"
