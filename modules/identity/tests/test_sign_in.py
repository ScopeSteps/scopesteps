"""Sign-in through an OpenID Connect provider: who may sign in, and the checks on the callback."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from scopesteps.identity.application.sign_in import (
    PENDING_SIGN_IN_LIFETIME,
    AuthorizationRequest,
    Callback,
    PendingSignIn,
    ProviderIdentity,
    ProviderSignIn,
    ProviderSubject,
    finish_sign_in,
    identify,
    safe_return_path,
    sign_out_at_provider,
    start_sign_in,
)
from scopesteps.identity.client import UserId
from scopesteps.identity.domain.errors import (
    AccountLinkedElsewhereError,
    NotInvitedError,
    ProviderEmailNotVerifiedError,
    SignInFailedError,
)
from scopesteps.identity.domain.session import Session, SessionId, SessionPolicy
from scopesteps.identity.domain.user import User
from scopesteps.identity.infrastructure.login_state import LoginStateSigner
from scopesteps.kernel.errors import DomainError

NOW = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
POLICY = SessionPolicy(absolute_lifetime=timedelta(hours=12), idle_timeout=timedelta(hours=2))
ISSUER = "https://sample-tenant.us.auth0.com/"
EDITOR = User(
    id=UserId(UUID("019a3a5e-0000-7000-8000-0000000000b1")),
    email="editor@scopesteps.local",
    display_name="Sample Editor",
    created_at=NOW,
    email_verified_at=NOW,
)
NEWCOMER_EMAIL = "newcomer@scopesteps.local"
ID_TOKEN = "header.claims.signature"  # noqa: S105 - a placeholder, not a real token


def _identity(
    email: str | None = NEWCOMER_EMAIL,
    *,
    verified: bool = True,
    subject: str = "auth0|newcomer",
    name: str | None = "Nia Newcomer",
) -> ProviderIdentity:
    return ProviderIdentity(
        subject=ProviderSubject(issuer=ISSUER, subject=subject),
        email=email,
        email_verified=verified,
        name=name,
    )


class InMemoryAccounts:
    def __init__(self, *users: User) -> None:
        self.users = {user.id: user for user in users}
        self.subjects: dict[UserId, ProviderSubject] = {}
        self.password_hashes: dict[UserId, str] = {}

    def by_provider_subject(self, subject: ProviderSubject) -> User | None:
        for user_id, linked in self.subjects.items():
            if linked == subject:
                return self.users[user_id]
        return None

    def by_email(self, email: str) -> User | None:
        return next((user for user in self.users.values() if user.email == email), None)

    def provider_subject_of(self, user_id: UserId) -> ProviderSubject | None:
        return self.subjects.get(user_id)

    def link_provider_subject(self, user_id: UserId, subject: ProviderSubject) -> None:
        self.subjects[user_id] = subject

    def add(self, user: User) -> None:
        self.users[user.id] = user

    def mark_verified(self, user_id: UserId, at: datetime) -> None:
        user = self.users[user_id]
        if user.email_verified_at is None:
            self.users[user_id] = replace(user, email_verified_at=at)

    def hand_over_to_provider(self, user_id: UserId, *, display_name: str | None) -> None:
        self.password_hashes.pop(user_id, None)
        if display_name is not None:
            self.users[user_id] = replace(self.users[user_id], display_name=display_name)


@dataclass
class InMemoryInvitations:
    open_for: set[str] = field(default_factory=set[str])

    def exists_for_email(self, email: str, now: datetime) -> bool:
        return email in self.open_for


class InMemorySessions:
    def __init__(self) -> None:
        self.sessions: dict[str, Session] = {}
        self.id_tokens: dict[SessionId, str] = {}

    def add(self, session: Session) -> None:
        self.sessions[session.token_hash] = session

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        return self.sessions.get(token_hash)

    def record_activity(self, session_id: SessionId, seen_at: datetime) -> None:
        raise AssertionError("not used")

    def delete_by_token_hash(self, token_hash: str) -> None:
        self.sessions.pop(token_hash, None)

    def delete_expired(self, now: datetime) -> None:
        self.sessions = {k: s for k, s in self.sessions.items() if s.expires_at > now}

    def attach_id_token(self, session_id: SessionId, id_token: str) -> None:
        self.id_tokens[session_id] = id_token

    def id_token_of(self, token_hash: str) -> str | None:
        session = self.sessions.get(token_hash)
        return None if session is None else self.id_tokens.get(session.id)


class FakeProvider:
    """Answers like a provider whose ID token checked out, for `identity`, and records what it
    was asked. A code or nonce other than the one it handed out is refused, as a real one is."""

    def __init__(self, identity: ProviderIdentity | None = None) -> None:
        self.identity = identity or _identity()
        self.requests: list[AuthorizationRequest] = []
        self.ended: list[tuple[str | None, str]] = []

    def authorization_url(self, request: AuthorizationRequest) -> str:
        self.requests.append(request)
        return f"https://idp.example/authorize?state={request.state}"

    def finish(self, *, code: str, code_verifier: str, nonce: str) -> ProviderSignIn:
        issued = self.requests[-1]
        if code != "good-code" or code_verifier != issued.code_verifier or nonce != issued.nonce:
            raise SignInFailedError("code, verifier or nonce does not match")
        return ProviderSignIn(identity=self.identity, id_token=ID_TOKEN)

    def end_session_url(self, *, id_token_hint: str | None, state: str) -> str:
        self.ended.append((id_token_hint, state))
        return f"https://idp.example/logout?state={state}"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("/projects/p1/backlog?version=2#top", "/projects/p1/backlog?version=2#top"),
        ("/invite/abc", "/invite/abc"),
        (None, "/"),
        ("", "/"),
        ("projects", "/"),
        ("//evil.example/path", "/"),
        ("/\\evil.example", "/"),
        ("https://evil.example/", "/"),
        ("/\x00evil", "/"),
        ("/api/v1/auth/login", "/"),
        ("/sign-in-problem?reason=NOT_INVITED", "/"),
        ("/signed-out", "/"),
    ],
)
def test_only_a_path_in_the_web_app_is_a_return_path(raw: str | None, expected: str) -> None:
    assert safe_return_path(raw) == expected


def test_start_hands_the_provider_fresh_secrets_and_keeps_a_safe_return_path() -> None:
    provider = FakeProvider()

    first = start_sign_in(provider, return_to="//evil.example", sign_up=True, now=NOW)
    second = start_sign_in(provider, return_to="/invite/abc", sign_up=False, now=NOW)

    assert first.pending.return_to == "/"
    assert second.pending.return_to == "/invite/abc"
    assert first.pending.expires_at == NOW + PENDING_SIGN_IN_LIFETIME
    asked = provider.requests
    assert [request.sign_up for request in asked] == [True, False]
    assert asked[0].state != asked[1].state
    assert asked[0].nonce != asked[1].nonce
    assert len(asked[0].code_verifier) >= 43, "RFC 7636's shortest verifier"
    assert first.url == f"https://idp.example/authorize?state={first.pending.state}"


@dataclass(frozen=True)
class IdentifyCase:
    users: tuple[User, ...]
    linked: dict[UserId, ProviderSubject]
    invited: set[str]
    identity: ProviderIdentity
    expected: type[DomainError] | str
    sign_up_allowed: frozenset[str] = frozenset()


IDENTIFY_CASES = {
    "a linked account signs in, whatever the email says now": IdentifyCase(
        users=(EDITOR,),
        linked={EDITOR.id: ProviderSubject(ISSUER, "auth0|editor")},
        invited=set(),
        identity=_identity("changed@elsewhere.example", verified=False, subject="auth0|editor"),
        expected=EDITOR.email,
    ),
    "an unknown person without an invitation is refused": IdentifyCase(
        users=(EDITOR,),
        linked={},
        invited=set(),
        identity=_identity(),
        expected=NotInvitedError,
    ),
    "an invited person with a verified email gets an account": IdentifyCase(
        users=(),
        linked={},
        invited={NEWCOMER_EMAIL},
        identity=_identity(NEWCOMER_EMAIL.upper()),
        expected=NEWCOMER_EMAIL,
    ),
    "an invited person whose email is not verified is refused": IdentifyCase(
        users=(),
        linked={},
        invited={NEWCOMER_EMAIL},
        identity=_identity(verified=False),
        expected=ProviderEmailNotVerifiedError,
    ),
    "a person without an email is refused": IdentifyCase(
        users=(),
        linked={},
        invited={NEWCOMER_EMAIL},
        identity=_identity(None),
        expected=ProviderEmailNotVerifiedError,
    ),
    "an existing account is linked by its verified email": IdentifyCase(
        users=(EDITOR,),
        linked={},
        invited=set(),
        identity=_identity(EDITOR.email, subject="auth0|editor"),
        expected=EDITOR.email,
    ),
    "an existing account is not linked by an unverified email": IdentifyCase(
        users=(EDITOR,),
        linked={},
        invited=set(),
        identity=_identity(EDITOR.email, verified=False, subject="auth0|someone"),
        expected=ProviderEmailNotVerifiedError,
    ),
    "an allowed email gets an account without an invitation": IdentifyCase(
        users=(),
        linked={},
        invited=set(),
        identity=_identity(NEWCOMER_EMAIL.upper()),
        expected=NEWCOMER_EMAIL,
        sign_up_allowed=frozenset({NEWCOMER_EMAIL}),
    ),
    "an allowed email that is not verified is refused": IdentifyCase(
        users=(),
        linked={},
        invited=set(),
        identity=_identity(verified=False),
        expected=ProviderEmailNotVerifiedError,
        sign_up_allowed=frozenset({NEWCOMER_EMAIL}),
    ),
    "an email not on the allow list still needs an invitation": IdentifyCase(
        users=(),
        linked={},
        invited=set(),
        identity=_identity(),
        expected=NotInvitedError,
        sign_up_allowed=frozenset({"someone.else@example.test"}),
    ),
    "an account linked to another subject is not taken over": IdentifyCase(
        users=(EDITOR,),
        linked={EDITOR.id: ProviderSubject(ISSUER, "auth0|editor")},
        invited=set(),
        identity=_identity(EDITOR.email, subject="google-oauth2|someone"),
        expected=AccountLinkedElsewhereError,
    ),
}


@pytest.mark.parametrize("case", IDENTIFY_CASES.values(), ids=IDENTIFY_CASES.keys())
def test_identify_finds_links_creates_or_refuses(case: IdentifyCase) -> None:
    accounts = InMemoryAccounts(*case.users)
    accounts.subjects.update(case.linked)
    invitations = InMemoryInvitations(set(case.invited))

    if isinstance(case.expected, str):
        actor = identify(
            accounts, invitations, case.identity, NOW, sign_up_allowed=case.sign_up_allowed
        )

        user = accounts.users[actor.user_id]
        assert user.email == case.expected
        assert user.email_verified_at is not None
        assert accounts.subjects[user.id] == case.identity.subject
    else:
        users_before = dict(accounts.users)
        with pytest.raises(case.expected):
            identify(
                accounts, invitations, case.identity, NOW, sign_up_allowed=case.sign_up_allowed
            )
        assert accounts.users == users_before
        assert accounts.subjects == case.linked


@pytest.mark.parametrize(
    ("claimed", "expected"),
    [
        ("Nia Newcomer", "Nia Newcomer"),
        (NEWCOMER_EMAIL, "newcomer"),
        (None, "newcomer"),
        ("  Nia\tNewcomer  ", "Nia Newcomer"),
        ("Nia​Newcomer", "newcomer"),
    ],
)
def test_a_new_account_is_named_by_the_provider_or_after_its_email(
    claimed: str | None, expected: str
) -> None:
    accounts = InMemoryAccounts()

    actor = identify(accounts, InMemoryInvitations({NEWCOMER_EMAIL}), _identity(name=claimed), NOW)

    assert actor.display_name == expected


PRE_REGISTERED = User(
    id=UserId(UUID("019a3a5e-0000-7000-8000-0000000000c1")),
    email=NEWCOMER_EMAIL,
    display_name="Someone Else",
    created_at=NOW,
)


@pytest.mark.parametrize(
    ("account", "expected_name"),
    [
        pytest.param(
            PRE_REGISTERED, "Nia Newcomer", id="unconfirmed: reset to the provider's name"
        ),
        pytest.param(
            replace(PRE_REGISTERED, display_name="Nia N.", email_verified_at=NOW),
            "Nia N.",
            id="confirmed: keeps its name",
        ),
    ],
)
def test_linking_an_account_by_email_drops_its_password(account: User, expected_name: str) -> None:
    accounts = InMemoryAccounts(account)
    accounts.password_hashes[account.id] = "a-password-someone-chose"

    actor = identify(accounts, InMemoryInvitations(), _identity(), NOW)

    assert actor.user_id == account.id
    assert actor.display_name == expected_name
    assert accounts.users[account.id].display_name == expected_name
    assert account.id not in accounts.password_hashes, "only the provider signs it in now"
    assert accounts.users[account.id].email_verified_at is not None
    assert accounts.subjects[account.id] == _identity().subject


def _started(provider: FakeProvider, return_to: str = "/projects/p1/chat") -> PendingSignIn:
    return start_sign_in(provider, return_to=return_to, sign_up=False, now=NOW).pending


def _finish(
    provider: FakeProvider,
    pending: PendingSignIn | None,
    callback: Callback,
    sessions: InMemorySessions | None = None,
    now: datetime = NOW,
) -> object:
    return finish_sign_in(
        provider,
        InMemoryAccounts(EDITOR),
        InMemoryInvitations({NEWCOMER_EMAIL}),
        sessions or InMemorySessions(),
        POLICY,
        pending,
        callback,
        presented_token=None,
        now=now,
    )


def test_a_matching_callback_starts_a_session_holding_the_id_token() -> None:
    provider = FakeProvider()
    pending = _started(provider)
    sessions = InMemorySessions()

    finished = finish_sign_in(
        provider,
        InMemoryAccounts(),
        InMemoryInvitations({NEWCOMER_EMAIL}),
        sessions,
        POLICY,
        pending,
        Callback(state=pending.state, code="good-code", error=None),
        presented_token=None,
        now=NOW,
    )

    assert finished.return_to == "/projects/p1/chat"
    assert sessions.id_tokens == {finished.signed_in.session.id: ID_TOKEN}
    assert finished.signed_in.token not in ID_TOKEN


@dataclass(frozen=True)
class Spoiled:
    """Changes to a good pending sign-in (None: there is none) and to its good callback."""

    pending: dict[str, object] | None
    callback: dict[str, object]


SPOILED_CALLBACKS = {
    "no pending sign-in": Spoiled(None, {}),
    "the pending sign-in expired": Spoiled({"expires_at": NOW}, {}),
    "another state": Spoiled({}, {"state": "forged"}),
    "no state": Spoiled({}, {"state": None}),
    "no code": Spoiled({}, {"code": None}),
    "the provider refused": Spoiled({}, {"error": "access_denied"}),
    "another code": Spoiled({}, {"code": "stolen-code"}),
    "another nonce": Spoiled({"nonce": "replayed"}, {}),
}


@pytest.mark.parametrize("spoiled", SPOILED_CALLBACKS.values(), ids=SPOILED_CALLBACKS.keys())
def test_a_callback_that_does_not_match_its_sign_in_is_refused(spoiled: Spoiled) -> None:
    provider = FakeProvider()
    good = _started(provider)
    pending = None if spoiled.pending is None else replace(good, **spoiled.pending)
    callback = replace(Callback(state=good.state, code="good-code", error=None), **spoiled.callback)
    sessions = InMemorySessions()

    with pytest.raises(SignInFailedError):
        _finish(provider, pending, callback, sessions)

    assert sessions.sessions == {}


def test_sign_out_hints_the_provider_with_the_sessions_id_token() -> None:
    provider = FakeProvider()
    pending = _started(provider)
    sessions = InMemorySessions()
    finished = finish_sign_in(
        provider,
        InMemoryAccounts(EDITOR),
        InMemoryInvitations({NEWCOMER_EMAIL}),
        sessions,
        POLICY,
        pending,
        Callback(state=pending.state, code="good-code", error=None),
        presented_token=None,
        now=NOW,
    )

    url = sign_out_at_provider(provider, sessions, token_hash=finished.signed_in.session.token_hash)
    anonymous = sign_out_at_provider(provider, sessions, token_hash=None)

    (hinted, state), (unhinted, _) = provider.ended
    assert hinted == ID_TOKEN
    assert unhinted is None
    assert url == f"https://idp.example/logout?state={state}"
    assert anonymous != url, "a fresh state each time"


def test_the_pending_sign_in_cookie_round_trips_and_refuses_tampering() -> None:
    signer = LoginStateSigner("s" * 32)
    pending = PendingSignIn(
        state="state-1",
        nonce="nonce-1",
        code_verifier="v" * 43,
        return_to="/invite/abc",
        expires_at=NOW,
    )
    sealed = signer.seal(pending)
    body, signature = sealed.split(".")
    forged_body = LoginStateSigner("s" * 32).seal(replace(pending, return_to="/evil")).split(".")[0]

    assert signer.open(sealed) == pending
    assert LoginStateSigner("t" * 32).open(sealed) is None, "another secret"
    assert signer.open(f"{forged_body}.{signature}") is None, "another body, same signature"
    assert signer.open(f"{body}.{signature[:-2]}") is None
    assert signer.open(None) is None
    assert signer.open("not-a-cookie") is None
    assert signer.open("x" * 5000) is None
