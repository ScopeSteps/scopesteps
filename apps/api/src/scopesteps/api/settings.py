from decimal import Decimal
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from scopesteps.agent.client import (
    FAKE_PROVIDER,
    REPLAY_PROVIDER,
    ModelProfile,
    OtlpConfig,
    load_profile,
    profile_ids,
)
from scopesteps.api.modules import MODULE_NAMES

LOCAL_ENVIRONMENTS = frozenset({"local", "test"})
# 256 bits as URL-safe base64, what `secrets.token_urlsafe(32)` gives.
MIN_OIDC_STATE_SECRET_CHARS = 32


class Settings(BaseSettings):
    # A failed check otherwise quotes its input, and a cross-field check's input is every
    # setting, secrets included.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    app_env: Literal["local", "test", "demo", "production"] = "local"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    database_url: str = "sqlite:///var/scopesteps.db"
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )
    enabled_modules: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: list(MODULE_NAMES)
    )
    # session: password sign-in and a session cookie. oidc: sign-in through an OpenID Connect
    # provider, then the same session cookie (ADR 0034; its settings are the OIDC_ block below).
    # local: every request acts as the seeded reviewer, an explicit opt-in for tests and scripted
    # local work (ADR 0007).
    auth_mode: Literal["local", "session", "oidc"] = "session"
    session_absolute_lifetime_minutes: int = Field(default=12 * 60, ge=5, le=7 * 24 * 60)
    session_idle_timeout_minutes: int = Field(default=2 * 60, ge=1)
    # The password `just seed` gives the synthetic accounts. Unset by default: no password is
    # committed, and the seed then leaves those accounts unable to sign in. Its length is checked
    # by the seed, not here: only the seed uses it.
    seed_account_password: SecretStr | None = None

    # Where links in emails point: the web app's address as people reach it.
    app_base_url: str = "http://localhost:5173"
    # Email switch. Off by default: nothing is sent or queued, invitations are shared by link,
    # and sign-up by email and emailing an invitation answer `503 EMAIL_DISABLED`. In-app
    # notifications are unchanged. Turn it on with the SMTP settings below (ADR 0019, 0021).
    email_enabled: bool = False
    # Emails (sign-up confirmation, invitations) go out over SMTP, which Postmark, Resend and
    # Amazon SES all accept, so switching service is a settings change (ADR 0019). The defaults
    # are the local Mailpit inbox from `just mail`, so development never emails a real person.
    email_from: str = "no-reply@scopesteps.local"
    smtp_host: str = "127.0.0.1"
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    # Encrypts the Jira API tokens projects connect with: a Fernet key, made with
    # `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
    # Unset, Jira cannot be connected (ADR 0029). Changing it makes saved tokens unreadable, so
    # every project connects again.
    jira_token_key: SecretStr | None = None
    # Where the background sender for Jira publishes runs: inside this API process, or in its
    # own (`scopesteps-jira-worker`), with this process sending nothing in the background.
    jira_publish_worker: Literal["in_process", "separate"] = "in_process"
    jira_publish_interval_seconds: float = Field(default=5, gt=0)

    # The checked-in model profile new runs pin: the model, effort and limits for each step
    # (ADR 0032). The API refuses to start while a provider it names has no API key. `replay`
    # answers from a recording instead of a model, for an offline demonstration or the
    # end-to-end test; it is local only, and runs made with it say they are a replay. `fake` is
    # for tests.
    model_profile: str = "claude-mix-v1"
    anthropic_api_key: SecretStr | None = None
    model_replay_file: Path | None = None
    # Local only: also write every successful result of the live providers to this file, so the
    # same flow can be replayed later with MODEL_PROFILE=replay.
    model_record_file: Path | None = None

    # Model calls in one run. A draft written in steps (ADR 0028) makes an outline and one call
    # per epic, each with a repair, so this leaves room for the 30-epic ceiling after two explore
    # calls. Token and cost limits are checked before every call as well.
    run_max_turns: int = Field(default=64, ge=1)
    run_max_tools: int = Field(default=8, ge=1)
    run_max_clarification_rounds: int = Field(default=2, ge=0)
    # A first draft goes on to suggest tasks for all its stories by itself: one tasks-v2 call per
    # ten stories. Off, tasks wait for someone to press "Suggest tasks".
    run_suggest_tasks_after_draft: bool = True
    # Room for a full draft: at 8,000 about one draft call in twenty was cut off, and the shorter
    # retry after a cut-off was cut off too. Each step's own limit, from its profile binding,
    # replaces it for that step's calls (ADR 0032).
    run_max_output_tokens: int = Field(default=16_000, ge=1)
    # Input + output + thinking tokens across the whole run, checked before every model call. Each
    # call sends every pinned source, so this leaves room at SOURCE_MAX_WORDS for a draft, its
    # repair and up to two explore calls (about 140,000 estimated tokens each at 60,000 words).
    run_max_total_tokens: int = Field(default=600_000, ge=1)
    # Estimated cost at paid rates, checked before every call (ADR 0032).
    run_cost_limit_usd: Decimal | None = Field(default=Decimal("1.50"), gt=0)
    # How long one advance may hold a run. It must outlast a step and its repair (two calls of the
    # profile's slowest step), or another request could take the run over while it still runs.
    run_lease_seconds: float = Field(default=900, gt=0)
    project_cost_limit_usd: Decimal | None = Field(default=Decimal("25"), gt=0)
    source_max_bytes: int = Field(default=512 * 1024, ge=1)
    # Word, PDF and WebVTT files carry images, layout or timings beside their words; the word
    # limit is what bounds their text (ADR 0025).
    source_max_document_bytes: int = Field(default=10 * 1024 * 1024, ge=1)
    # Across a project's current sources: several one-hour meetings (8,000 to 9,000 words each)
    # and their documents. A run on more than fits the model or RUN_MAX_TOTAL_TOKENS is refused
    # before it starts.
    source_max_words: int = Field(default=60_000, ge=1)
    # How often the API looks for notification emails that are due.
    notification_job_interval_seconds: float = Field(default=30, gt=0)

    # Export model-call traces and metrics over OTLP/HTTP when an endpoint is set; otherwise they
    # go to the log (ADR 0022). The standard OpenTelemetry names, read here so `.env` reaches them.
    otel_exporter_otlp_endpoint: str | None = None
    # `key=value` pairs separated by commas, such as a backend's API key: a secret.
    otel_exporter_otlp_headers: SecretStr | None = None
    otel_service_name: str = "scopesteps-api"

    # Sign-in through an OpenID Connect provider, used when AUTH_MODE=oidc (ADR 0034); all five
    # are required then and ignored otherwise. The provider is Auth0: a Regular Web Application
    # with the Authorization Code grant only.
    # The issuer exactly as the provider names it; for Auth0 `https://<tenant>.us.auth0.com/`,
    # with the trailing slash. Its discovery document is read at the first sign-in.
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret: SecretStr | None = None
    # The API's callback as the browser reaches it, registered with the provider:
    # `<APP_BASE_URL>/api/v1/auth/callback`.
    oidc_redirect_url: str | None = None
    # Signs the short-lived cookie that carries a sign-in's state, nonce and PKCE verifier from
    # login to callback. At least 32 characters, e.g. from `secrets.token_urlsafe(32)`. Changing
    # it only fails the sign-ins under way.
    oidc_state_secret: SecretStr | None = None
    # Emails, comma-separated, that may sign up without an invitation: the first people of an
    # empty server, who have nobody to invite them. They start with no projects. Everyone else
    # still needs an invitation. Keep it short.
    oidc_sign_up_allowed_emails: Annotated[list[str], NoDecode] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_oidc_settings(self) -> Self:
        if self.auth_mode != "oidc":
            return self
        required = {
            "OIDC_ISSUER": self.oidc_issuer,
            "OIDC_CLIENT_ID": self.oidc_client_id,
            "OIDC_CLIENT_SECRET": self.oidc_client_secret,
            "OIDC_REDIRECT_URL": self.oidc_redirect_url,
            "OIDC_STATE_SECRET": self.oidc_state_secret,
        }
        missing = [name for name, value in required.items() if value is None]
        if missing:
            raise ValueError(f"AUTH_MODE=oidc requires {', '.join(missing)}")
        # Errors name the setting and never repeat its value: some of these are secrets.
        if not _is_web_url(self.oidc_issuer, https_only=True):
            raise ValueError("OIDC_ISSUER must be an https:// URL")
        if not _is_web_url(self.oidc_redirect_url, https_only=not self.is_local_environment):
            raise ValueError("OIDC_REDIRECT_URL must be an https:// URL (http:// only locally)")
        secret = self.oidc_state_secret
        if secret is not None and len(secret.get_secret_value()) < MIN_OIDC_STATE_SECRET_CHARS:
            raise ValueError(
                f"OIDC_STATE_SECRET must be at least {MIN_OIDC_STATE_SECRET_CHARS} characters"
            )
        return self

    # Hosting on Render (ADR 0033). The container sets API_HOST=0.0.0.0; these settings change
    # nothing locally while they are unset.
    # The port the host assigns. Set, it replaces API_PORT.
    port: int | None = Field(default=None, ge=1, le=65535)
    # Addresses or CIDR ranges of the proxies whose headers say who the client is and which scheme
    # it used, so per-IP rate limits and the access log see the client and not the proxy. Never
    # `*` behind a proxy that appends to a header the client sent: the client could then choose
    # its own address.
    forwarded_allow_ips: str = "127.0.0.1"
    # The header a trusted proxy sets to the client's address, read before X-Forwarded-For. On
    # Render, `True-Client-IP`: its edge overwrites it, while X-Forwarded-For keeps what the client
    # sent and ends with the edge's own address (ADR 0033).
    client_ip_header: str | None = None
    # The built web app (`apps/web/dist`) to serve from the API's own origin. Unset, the API
    # serves only itself and the Vite dev server proxies to it.
    web_dist_dir: Path | None = None

    @field_validator("database_url")
    @classmethod
    def use_the_psycopg_driver(cls, value: str) -> str:
        """Hosts hand out `postgres://` or `postgresql://` URLs; SQLAlchemy would read those as
        psycopg2, which is not installed."""
        scheme, separator, rest = value.partition("://")
        if separator and scheme in {"postgres", "postgresql"}:
            return f"postgresql+psycopg://{rest}"
        return value

    @property
    def listen_port(self) -> int:
        return self.api_port if self.port is None else self.port

    @field_validator(
        "cors_allowed_origins", "enabled_modules", "oidc_sign_up_allowed_emails", mode="before"
    )
    @classmethod
    def split_comma_separated(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("model_profile")
    @classmethod
    def reject_unknown_profiles(cls, value: str) -> str:
        if value not in profile_ids():
            raise ValueError(
                f"Unknown MODEL_PROFILE {value!r}; known profiles: {', '.join(profile_ids())}"
            )
        return value

    @field_validator("enabled_modules")
    @classmethod
    def reject_unknown_modules(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - set(MODULE_NAMES))
        if unknown:
            raise ValueError(f"Unknown modules in ENABLED_MODULES: {', '.join(unknown)}")
        return value

    @model_validator(mode="after")
    def check_local_auth_is_local_only(self) -> Self:
        if self.auth_mode == "local" and (
            not self.is_local_environment or not _is_loopback_host(self.api_host)
        ):
            raise ValueError(
                "AUTH_MODE=local requires APP_ENV=local or test and a loopback API_HOST"
            )
        return self

    @model_validator(mode="after")
    def check_idle_timeout_fits_the_session_lifetime(self) -> Self:
        if self.session_idle_timeout_minutes > self.session_absolute_lifetime_minutes:
            raise ValueError(
                "SESSION_IDLE_TIMEOUT_MINUTES must not exceed SESSION_ABSOLUTE_LIFETIME_MINUTES"
            )
        return self

    @model_validator(mode="after")
    def check_lease_outlasts_a_step(self) -> Self:
        longest = self.profile().longest_timeout_seconds
        if self.run_lease_seconds < 2 * longest:
            raise ValueError(
                f"RUN_LEASE_SECONDS must be at least twice the longest step timeout of "
                f"MODEL_PROFILE={self.model_profile} ({2 * longest} s)"
            )
        return self

    @model_validator(mode="after")
    def check_replay_fake_and_recording_are_local_only(self) -> Self:
        providers = self.profile().providers
        name = f"MODEL_PROFILE={self.model_profile}"
        if REPLAY_PROVIDER in providers:
            if not self.is_local_environment:
                raise ValueError(f"{name} replays a recording and requires APP_ENV=local or test")
            if self.model_replay_file is None:
                raise ValueError(f"{name} requires MODEL_REPLAY_FILE")
        if FAKE_PROVIDER in providers and self.app_env != "test":
            raise ValueError(f"{name} answers from scripted results and requires APP_ENV=test")
        if self.model_record_file is not None:
            if not self.is_local_environment:
                raise ValueError("MODEL_RECORD_FILE requires APP_ENV=local or test")
            if providers & {REPLAY_PROVIDER, FAKE_PROVIDER}:
                raise ValueError("MODEL_RECORD_FILE requires a live MODEL_PROFILE")
        return self

    @property
    def is_local_environment(self) -> bool:
        return self.app_env in LOCAL_ENVIRONMENTS

    def profile(self) -> ModelProfile:
        return load_profile(self.model_profile)

    def missing_model_keys(self) -> list[str]:
        """The settings the chosen profile needs and does not have. The API refuses to start
        until this is empty (ADR 0032)."""
        needed = {"anthropic": ("ANTHROPIC_API_KEY", self.anthropic_api_key)}
        missing: list[str] = []
        for provider in sorted(self.profile().providers - {REPLAY_PROVIDER, FAKE_PROVIDER}):
            key, value = needed.get(provider, (f"a key for provider {provider!r}", None))
            if value is None:
                missing.append(key)
        return missing

    def otlp_export(self) -> OtlpConfig | None:
        """Where model-call telemetry is exported, or None to keep it in the log."""
        if self.otel_exporter_otlp_endpoint is None:
            return None
        return OtlpConfig(
            endpoint=self.otel_exporter_otlp_endpoint,
            service_name=self.otel_service_name,
            headers=None
            if self.otel_exporter_otlp_headers is None
            else self.otel_exporter_otlp_headers.get_secret_value(),
        )


def _is_web_url(value: str | None, *, https_only: bool) -> bool:
    if value is None:
        return False
    parts = urlsplit(value)
    schemes = {"https"} if https_only else {"https", "http"}
    return parts.scheme in schemes and bool(parts.netloc)


def _is_loopback_host(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
