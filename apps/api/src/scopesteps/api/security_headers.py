"""Response headers that keep browsers from framing the app, sniffing types or running scripts
from anywhere but the app's own origin."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# The built web app loads only its own hashed files: no inline script or style, no CDN. The one
# exception is a frame: the landing page's demo videos play in YouTube's privacy-enhanced player,
# which it adds only when a visitor chooses to play one.
APP_POLICY = (
    "default-src 'self'; frame-src https://www.youtube-nocookie.com; "
    "base-uri 'none'; object-src 'none'; frame-ancestors 'none'"
)
# FastAPI's Swagger UI page loads its script and styles from jsDelivr and starts with an inline
# script, so `/docs` needs a looser policy than the app.
DOCS_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "base-uri 'none'; object-src 'none'; frame-ancestors 'none'"
)
DOCS_PATHS = frozenset({"/docs", "/docs/oauth2-redirect"})
# One year, the value browsers' preload lists ask for. Without includeSubDomains: the app does
# not own its parent domain's other hosts.
HSTS = "max-age=31536000"


class SecurityHeadersMiddleware:
    """Adds the headers to every HTTP response, leaving any a route set itself."""

    def __init__(self, app: ASGIApp, *, strict_transport: bool) -> None:
        self.app = app
        self.strict_transport = strict_transport

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {
            "Content-Security-Policy": DOCS_POLICY if scope["path"] in DOCS_PATHS else APP_POLICY,
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        }
        if self.strict_transport:
            headers["Strict-Transport-Security"] = HSTS

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                response_headers = MutableHeaders(scope=message)
                for name, value in headers.items():
                    response_headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, send_with_headers)
