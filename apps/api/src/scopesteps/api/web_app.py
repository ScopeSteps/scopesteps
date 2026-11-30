"""Serves the built web app from the API's own origin (ADR 0033).

Any GET outside the API's own paths gets the file of that name from the build, or `index.html`
so the browser router can draw the page. The API's paths never reach this route, so an unknown
API path is still a JSON 404 and a wrong method still a 405.
"""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from starlette.convertors import Convertor, register_url_convertor
from starlette.responses import FileResponse, Response

# First path segments the API owns. `docs` and `openapi.json` exist outside production only,
# and are still never answered with the web app.
API_SEGMENTS = ("api", "health", "docs", "openapi.json")
# Vite names these files after their content, so a browser may keep them for good.
HASHED_ASSETS = "assets/"
IMMUTABLE = "public, max-age=31536000, immutable"
# Must be checked on every load, or a browser keeps an index naming assets a deploy removed.
REVALIDATE = "no-cache"


class _WebAppPathConvertor(Convertor[str]):
    regex = r"(?!(?:" + "|".join(re.escape(s) for s in API_SEGMENTS) + r")(?:/|$)).*"

    def convert(self, value: str) -> str:
        return value

    def to_string(self, value: str) -> str:
        return value


register_url_convertor("web_app_path", _WebAppPathConvertor())


def mount_web_app(app: FastAPI, dist: Path) -> None:
    """Adds the route last: every API route is matched before it."""
    root = dist.resolve()
    index = root / "index.html"
    if not index.is_file():
        raise ValueError(f"WEB_DIST_DIR has no index.html: {root}")

    def serve(request: Request) -> Response:
        path: str = request.path_params["path"]
        file = (root / path).resolve()
        if path and file.is_relative_to(root) and file.is_file():
            cache = IMMUTABLE if path.startswith(HASHED_ASSETS) else REVALIDATE
            return FileResponse(file, headers={"Cache-Control": cache})
        if path.startswith(HASHED_ASSETS) or "." in Path(path).name:
            # A missing file, not a page: answering with HTML would hand a script tag a web page.
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
        return FileResponse(index, headers={"Cache-Control": REVALIDATE})

    app.add_route("/{path:web_app_path}", serve, methods=["GET", "HEAD"], include_in_schema=False)
