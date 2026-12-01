"""Builds sign-in through the OpenID Connect provider from the settings (ADR 0034)."""

from scopesteps.api.settings import Settings
from scopesteps.identity.domain.user import normalise_email
from scopesteps.identity.http.oidc import SIGNED_OUT_PATH, OidcSignIn
from scopesteps.identity.infrastructure.login_state import LoginStateSigner
from scopesteps.identity.infrastructure.oidc import AuthlibOidcProvider, OidcClientConfig


def oidc_sign_in_for(settings: Settings) -> OidcSignIn | None:
    """None unless `AUTH_MODE=oidc`, whose settings `Settings` has already checked."""
    if (
        settings.auth_mode != "oidc"
        or settings.oidc_issuer is None
        or settings.oidc_client_id is None
        or settings.oidc_client_secret is None
        or settings.oidc_redirect_url is None
        or settings.oidc_state_secret is None
    ):
        return None
    provider = AuthlibOidcProvider(
        OidcClientConfig(
            issuer=settings.oidc_issuer,
            client_id=settings.oidc_client_id,
            client_secret=settings.oidc_client_secret.get_secret_value(),
            redirect_url=settings.oidc_redirect_url,
            post_logout_redirect_url=f"{settings.app_base_url.rstrip('/')}{SIGNED_OUT_PATH}",
        )
    )
    return OidcSignIn(
        provider=provider,
        signer=LoginStateSigner(settings.oidc_state_secret.get_secret_value()),
        secure=not settings.is_local_environment,
        sign_up_allowed=frozenset(
            normalise_email(email) for email in settings.oidc_sign_up_allowed_emails
        ),
    )
