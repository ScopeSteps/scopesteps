"""Sign-in through an OpenID Connect provider, as a backend-for-frontend (ADR 0034).

The server runs the Authorization Code flow with PKCE. The browser carries only the pending
sign-in in a short-lived signed cookie and, afterwards, the same session cookie as a password
sign-in (ADR 0007). A person is found by the provider's issuer and subject, never by email; an
email the provider has verified links an existing account once, or lets an invited person in.
"""

import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from urllib.parse import urlsplit

from scopesteps.identity.application.sessions import SessionStore, SignedIn, start_session
from scopesteps.identity.client import Actor, UserId
from scopesteps.identity.domain.errors import (
    AccountLinkedElsewhereError,
    NotInvitedError,
    ProviderEmailNotVerifiedError,
    SignInFailedError,
)
from scopesteps.identity.domain.profile import (
    MAX_DISPLAY_NAME_CHARS,
    InvalidProfileError,
    normalize_profile,
)
from scopesteps.identity.domain.session import SessionId, SessionPolicy
from scopesteps.identity.domain.user import User, is_valid_email, normalise_email
from scopesteps.kernel.ids import new_id

# Long enough to log in, sign up and confirm an email in another tab, short enough that a
# forgotten login page cannot be finished much later.
PENDING_SIGN_IN_LIFETIME = timedelta(minutes=15)

# 256 bits from the operating system's CSPRNG for the state, the nonce and the PKCE verifier. The
# verifier is then 43 characters, the shortest RFC 7636 allows.
_SECRET_BYTES = 32

# Pages a sign-in never returns to: they would start or end the same sign-in again.
_NOT_A_RETURN_PATH = ("/api/", "/sign-in", "/sign-up", "/signed-out")

_UNNAMED = "New member"


@dataclass(frozen=True)
class ProviderSubject:
    """Who a person is at the provider: the ID token's `iss` and `sub`, unique together."""

    issuer: str
    subject: str


@dataclass(frozen=True)
class ProviderIdentity:
    """What a verified ID token says about the person."""

    subject: ProviderSubject
    email: str | None
    email_verified: bool
    name: str | None


@dataclass(frozen=True)
class ProviderSignIn:
    identity: ProviderIdentity
    id_token: str
    """The raw ID token, kept only to send as `id_token_hint` at sign-out."""


@dataclass(frozen=True)
class PendingSignIn:
    """A sign-in sent to the provider and not back yet. It lives only in the signed cookie."""

    state: str
    nonce: str
    code_verifier: str
    return_to: str
    expires_at: datetime


@dataclass(frozen=True)
class AuthorizationRequest:
    state: str
    nonce: str
    code_verifier: str
    sign_up: bool
    """Open the provider's sign-up screen rather than its login screen."""


class IdentityProvider(Protocol):
    def authorization_url(self, request: AuthorizationRequest) -> str: ...

    def finish(self, *, code: str, code_verifier: str, nonce: str) -> ProviderSignIn:
        """Exchange the code and verify the ID token: signature, issuer, audience, expiry and
        nonce. Raises `SignInFailedError` for anything that does not check out."""
        ...

    def end_session_url(self, *, id_token_hint: str | None, state: str) -> str:
        """Where the browser goes to sign out at the provider, then come back to the app."""
        ...


class ProviderAccounts(Protocol):
    def by_provider_subject(self, subject: ProviderSubject) -> User | None: ...

    def by_email(self, email: str) -> User | None:
        """`email` is normalised."""
        ...

    def provider_subject_of(self, user_id: UserId) -> ProviderSubject | None: ...

    def link_provider_subject(self, user_id: UserId, subject: ProviderSubject) -> None: ...

    def add(self, user: User) -> None:
        """Insert within the caller's transaction."""
        ...

    def mark_verified(self, user_id: UserId, at: datetime) -> None: ...

    def hand_over_to_provider(self, user_id: UserId, *, display_name: str | None) -> None:
        """Clear the password, so the account signs in only through the provider, and replace
        the display name when one is given."""
        ...


class OpenInvitations(Protocol):
    def exists_for_email(self, email: str, now: datetime) -> bool:
        """Whether any project has an invitation for `email` (normalised) that still works."""
        ...


class ProviderSessions(SessionStore, Protocol):
    def attach_id_token(self, session_id: SessionId, id_token: str) -> None: ...

    def id_token_of(self, token_hash: str) -> str | None: ...


@dataclass(frozen=True)
class StartedSignIn:
    url: str
    pending: PendingSignIn


@dataclass(frozen=True)
class FinishedSignIn:
    signed_in: SignedIn
    return_to: str


def safe_return_path(raw: str | None) -> str:
    """A path in the web app, or `/` for anything else, so a crafted login link cannot send the
    person to another site (`//evil.example`, `https://…`, `/\\evil.example`) afterwards."""
    if raw is None or not raw.startswith("/") or raw.startswith("//") or "\\" in raw:
        return "/"
    if any(not char.isprintable() for char in raw):
        return "/"
    parts = urlsplit(raw)
    if parts.scheme or parts.netloc or parts.path.startswith(_NOT_A_RETURN_PATH):
        return "/"
    return raw


def start_sign_in(
    provider: IdentityProvider, *, return_to: str | None, sign_up: bool, now: datetime
) -> StartedSignIn:
    pending = PendingSignIn(
        state=secrets.token_urlsafe(_SECRET_BYTES),
        nonce=secrets.token_urlsafe(_SECRET_BYTES),
        code_verifier=secrets.token_urlsafe(_SECRET_BYTES),
        return_to=safe_return_path(return_to),
        expires_at=now + PENDING_SIGN_IN_LIFETIME,
    )
    url = provider.authorization_url(
        AuthorizationRequest(
            state=pending.state,
            nonce=pending.nonce,
            code_verifier=pending.code_verifier,
            sign_up=sign_up,
        )
    )
    return StartedSignIn(url=url, pending=pending)


@dataclass(frozen=True)
class Callback:
    """What the provider sent back in the redirect's query string."""

    state: str | None
    code: str | None
    error: str | None


def finish_sign_in(
    provider: IdentityProvider,
    accounts: ProviderAccounts,
    invitations: OpenInvitations,
    sessions: ProviderSessions,
    policy: SessionPolicy,
    pending: PendingSignIn | None,
    callback: Callback,
    *,
    presented_token: str | None,
    now: datetime,
    sign_up_allowed: frozenset[str] = frozenset(),
) -> FinishedSignIn:
    """Check the callback against the pending sign-in, identify the person and start a session.

    Raises `SignInFailedError` for a stale, forged or refused callback, and the account errors of
    `identify` for a person who may not sign in.
    """
    if pending is None or now >= pending.expires_at:
        raise SignInFailedError("no pending sign-in, or it expired")
    if callback.state is None or not hmac.compare_digest(callback.state, pending.state):
        raise SignInFailedError("state does not match")
    if callback.error is not None:
        raise SignInFailedError(f"provider answered {callback.error}")
    if not callback.code:
        raise SignInFailedError("no code")
    verified = provider.finish(
        code=callback.code, code_verifier=pending.code_verifier, nonce=pending.nonce
    )
    actor = identify(accounts, invitations, verified.identity, now, sign_up_allowed=sign_up_allowed)
    signed_in = start_session(sessions, policy, actor, presented_token=presented_token, now=now)
    sessions.attach_id_token(signed_in.session.id, verified.id_token)
    return FinishedSignIn(signed_in=signed_in, return_to=pending.return_to)


def identify(
    accounts: ProviderAccounts,
    invitations: OpenInvitations,
    identity: ProviderIdentity,
    now: datetime,
    *,
    sign_up_allowed: frozenset[str] = frozenset(),
) -> Actor:
    """The account the provider's person signs in as.

    A linked account is found by issuer and subject. Otherwise the provider must have verified
    the email: it links the account with that email, if that account is not linked to someone
    else, or creates one when the email has an invitation that still works or is in
    `sign_up_allowed` (normalised emails; the first people of an empty server, who have nobody to
    invite them). Anyone else is refused, so sign-ups at the provider alone never reach the app.

    A linked account loses its password. One whose email nobody had confirmed also takes the
    provider's name: whoever signed up with that address may not own it, and must not keep a
    password or name on the account its owner now proves.
    """
    linked = accounts.by_provider_subject(identity.subject)
    if linked is not None:
        return Actor(user_id=linked.id, display_name=linked.display_name)
    email = normalise_email(identity.email or "")
    if not identity.email_verified or not is_valid_email(email):
        raise ProviderEmailNotVerifiedError
    existing = accounts.by_email(email)
    if existing is not None:
        if accounts.provider_subject_of(existing.id) is not None:
            raise AccountLinkedElsewhereError
        unconfirmed = existing.email_verified_at is None
        display_name = _display_name(identity.name, email) if unconfirmed else None
        accounts.hand_over_to_provider(existing.id, display_name=display_name)
        accounts.link_provider_subject(existing.id, identity.subject)
        accounts.mark_verified(existing.id, now)
        return Actor(user_id=existing.id, display_name=display_name or existing.display_name)
    if email not in sign_up_allowed and not invitations.exists_for_email(email, now):
        raise NotInvitedError
    user = User(
        id=UserId(new_id()),
        email=email,
        display_name=_display_name(identity.name, email),
        created_at=now,
        email_verified_at=now,
    )
    accounts.add(user)
    accounts.link_provider_subject(user.id, identity.subject)
    return Actor(user_id=user.id, display_name=user.display_name)


def sign_out_at_provider(
    provider: IdentityProvider, sessions: ProviderSessions, *, token_hash: str | None
) -> str:
    """The provider's sign-out address for the presented session, read before the session ends.

    The ID token goes in it as a hint, so the provider can sign the person out without asking
    whether it was really them. Without one (a session from a password sign-in), the provider
    asks.
    """
    id_token = None if token_hash is None else sessions.id_token_of(token_hash)
    return provider.end_session_url(
        id_token_hint=id_token, state=secrets.token_urlsafe(_SECRET_BYTES)
    )


def _display_name(claimed: str | None, email: str) -> str:
    """The provider's name for the person, unless it is only their email again, as for a
    password account at Auth0; then the part of the email before the @. They can change it."""
    candidates = [email.split("@", 1)[0]]
    if claimed and "@" not in claimed:
        candidates.insert(0, claimed)
    for candidate in candidates:
        try:
            return normalize_profile(candidate[:MAX_DISPLAY_NAME_CHARS], "", "").display_name
        except InvalidProfileError:
            continue
    return _UNNAMED
