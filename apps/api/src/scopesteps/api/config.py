"""What the web app needs to know about how this server is set up, before anyone signs in."""

from typing import Literal

from fastapi import APIRouter, Request, status
from pydantic import BaseModel, Field

from scopesteps.infrastructure.http import ErrorResponse

router = APIRouter(tags=["config"])

AuthMode = Literal["local", "session", "oidc"]


class AppConfigResponse(BaseModel):
    """Public: it says which features are on, never a setting's value or a secret."""

    auth_mode: AuthMode = Field(
        description="How people sign in: `session` with the app's own email and password form, "
        "`oidc` by being sent to `GET /api/v1/auth/login` (ADR 0034), `local` not at all."
    )
    email_enabled: bool = Field(
        description="False: nothing is emailed, so the app hides email choices and invitations "
        "are shared by link only."
    )


@router.get("/config", responses={status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}})
def get_app_config(request: Request) -> AppConfigResponse:
    """How this server is set up, for the web app. Needs no session."""
    auth_mode: AuthMode = request.app.state.auth_mode
    email_enabled: bool = request.app.state.email_enabled
    return AppConfigResponse(auth_mode=auth_mode, email_enabled=email_enabled)
