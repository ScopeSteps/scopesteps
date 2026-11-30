"""What the web app needs to know about this deployment before anyone signs in."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from scopesteps.api.settings import Settings

router = APIRouter(tags=["config"])


class PublicConfigResponse(BaseModel):
    """Holds nothing secret: anyone can read it without a session."""

    auth_mode: Literal["local", "session", "oidc"] = Field(
        description="How people sign in: `session` with the app's own email and password form, "
        "`oidc` by being sent to `GET /api/v1/auth/login` (ADR 0033), `local` not at all."
    )


def public_config(settings: Settings) -> PublicConfigResponse:
    return PublicConfigResponse(auth_mode=settings.auth_mode)


@router.get("/config")
def read_public_config(request: Request) -> PublicConfigResponse:
    config: PublicConfigResponse = request.app.state.public_config
    return config
