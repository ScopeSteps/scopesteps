from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ClientFactory = Callable[..., TestClient]

INDEX = "<!doctype html><div id=root></div>"
SCRIPT = "console.log('app')"


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    root = tmp_path / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text(INDEX)
    (root / "assets" / "index-abc123.js").write_text(SCRIPT)
    (tmp_path / "secret.txt").write_text("outside the build")
    return root


@pytest.fixture
def web(seeded_database_url: str, make_client: ClientFactory, dist: Path) -> TestClient:
    return make_client(seeded_database_url, web_dist_dir=dist)


@pytest.mark.parametrize(
    "path", ["/", "/projects/0190a0b0-0000-7000-8000-000000000000/backlog", "/invite/abc_-123"]
)
def test_client_side_routes_get_the_index(web: TestClient, path: str) -> None:
    response = web.get(path)

    assert response.status_code == 200
    assert response.text == INDEX
    assert response.headers["Cache-Control"] == "no-cache"


def test_hashed_assets_are_served_and_cached_for_good(web: TestClient) -> None:
    response = web.get("/assets/index-abc123.js")

    assert response.status_code == 200
    assert response.text == SCRIPT
    assert response.headers["Cache-Control"] == "public, max-age=31536000, immutable"


@pytest.mark.parametrize("path", ["/assets/index-gone.js", "/favicon.ico"])
def test_a_missing_file_is_a_404_not_the_index(web: TestClient, path: str) -> None:
    response = web.get(path)

    assert response.status_code == 404
    assert INDEX not in response.text


@pytest.mark.parametrize("path", ["/..%2Fsecret.txt", "/assets/..%2F..%2Fsecret.txt"])
def test_files_outside_the_build_are_never_served(web: TestClient, path: str) -> None:
    response = web.get(path)

    assert "outside the build" not in response.text


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [
        ("GET", "/health/live", 200),
        ("GET", "/api/v1/no-such-route", 404),
        ("GET", "/api", 404),
        ("GET", "/health", 404),
        ("POST", "/api/v1/no-such-route", 404),
        ("GET", "/openapi.json", 200),
    ],
)
def test_api_paths_are_never_answered_with_the_web_app(
    web: TestClient, method: str, path: str, status: int
) -> None:
    response = web.request(method, path, json={})

    assert response.status_code == status
    assert INDEX not in response.text


def test_the_web_app_is_not_in_the_api_contract(web: TestClient) -> None:
    paths = web.get("/openapi.json").json()["paths"]

    assert all(path.startswith(("/api/", "/health/")) for path in paths)


def test_without_a_build_the_api_serves_only_itself(client: TestClient) -> None:
    assert client.get("/projects").status_code == 404


def test_a_build_without_an_index_refuses_to_start(
    seeded_database_url: str, make_client: ClientFactory, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match=r"index\.html"):
        make_client(seeded_database_url, web_dist_dir=tmp_path)
