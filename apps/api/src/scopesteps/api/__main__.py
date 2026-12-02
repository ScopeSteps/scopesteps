import uvicorn

from scopesteps.api.settings import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "scopesteps.api.main:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.listen_port,
        # The app reads the proxy's headers itself (ForwardedClientMiddleware), so uvicorn must not
        # rewrite the client first.
        proxy_headers=False,
        reload=settings.app_env == "local",
    )


if __name__ == "__main__":
    main()
