"""What the web app needs to know about how this server is set up, before anyone signs in."""

from fastapi import APIRouter, Request, status
from pydantic import BaseModel, Field

from scopesteps.infrastructure.http import ErrorResponse

router = APIRouter(tags=["config"])


class AppConfigResponse(BaseModel):
    """Public: it says which features are on, never a setting's value or a secret."""

    email_enabled: bool = Field(
        description="False: nothing is emailed, so the app hides email choices and invitations "
        "are shared by link only."
    )


@router.get("/config", responses={status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}})
def get_app_config(request: Request) -> AppConfigResponse:
    """How this server is set up, for the web app. Needs no session."""
    email_enabled: bool = request.app.state.email_enabled
    return AppConfigResponse(email_enabled=email_enabled)
