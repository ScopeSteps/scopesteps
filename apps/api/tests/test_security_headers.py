import pytest
from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route

from scopesteps.api.security_headers import APP_POLICY, DOCS_POLICY, SecurityHeadersMiddleware


def _client(*, strict_transport: bool) -> TestClient:
    def page(_: Request) -> Response:
        return PlainTextResponse("ok")

    def framed(_: Request) -> Response:
        return PlainTextResponse("ok", headers={"X-Frame-Options": "SAMEORIGIN"})

    app = Starlette(routes=[Route("/page", page), Route("/docs", page), Route("/framed", framed)])
    app.add_middleware(SecurityHeadersMiddleware, strict_transport=strict_transport)
    return TestClient(app)


@pytest.mark.parametrize(
    ("header", "value"),
    [
        ("Content-Security-Policy", APP_POLICY),
        ("X-Frame-Options", "DENY"),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        ("Strict-Transport-Security", "max-age=31536000"),
    ],
)
def test_every_response_carries_the_security_headers(header: str, value: str) -> None:
    response = _client(strict_transport=True).get("/page")

    assert response.headers[header] == value


def test_strict_transport_is_left_out_when_turned_off() -> None:
    response = _client(strict_transport=False).get("/page")

    assert "Strict-Transport-Security" not in response.headers


def test_the_docs_page_may_load_swagger_from_its_cdn() -> None:
    response = _client(strict_transport=False).get("/docs")

    assert response.headers["Content-Security-Policy"] == DOCS_POLICY


def test_a_header_the_route_set_is_kept() -> None:
    response = _client(strict_transport=False).get("/framed")

    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"


def test_the_app_policy_allows_only_the_apps_own_files() -> None:
    directives: dict[str, str] = {}
    for part in APP_POLICY.split("; "):
        name, _, value = part.partition(" ")
        directives[name] = value

    assert directives["default-src"] == "'self'"
    assert directives["frame-ancestors"] == "'none'"
    assert "script-src" not in directives
    assert "'unsafe-inline'" not in APP_POLICY


def test_the_api_sends_the_headers_without_hsts_locally(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.headers["Content-Security-Policy"] == APP_POLICY
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "Strict-Transport-Security" not in response.headers


def test_error_responses_carry_the_headers_too(client: TestClient) -> None:
    response = client.get("/api/v1/no-such-route")

    assert response.status_code == 404
    assert response.headers["X-Frame-Options"] == "DENY"
