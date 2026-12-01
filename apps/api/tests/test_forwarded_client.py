import asyncio
from dataclasses import dataclass, field

import pytest
from starlette.types import Message, Receive, Scope, Send

from scopesteps.api.forwarded import ForwardedClientMiddleware, TrustedProxies

RENDER_PROXIES = "127.0.0.1"


@dataclass(frozen=True)
class Case:
    peer: str
    headers: dict[str, str] = field(default_factory=dict[str, str])
    client_ip_header: str | None = "True-Client-IP"
    trusted: str = RENDER_PROXIES
    expected_client: str = ""
    expected_scheme: str = "http"


CASES = {
    "Render: the edge's True-Client-IP is the client": Case(
        peer="127.0.0.1",
        headers={
            "true-client-ip": "203.0.113.7",
            "x-forwarded-for": "198.51.100.1, 203.0.113.7, 172.71.1.2, 10.236.26.156",
            "x-forwarded-proto": "https",
        },
        expected_client="203.0.113.7",
        expected_scheme="https",
    ),
    "an untrusted peer keeps its own address and scheme": Case(
        peer="198.51.100.9",
        headers={"true-client-ip": "203.0.113.7", "x-forwarded-proto": "https"},
        expected_client="198.51.100.9",
    ),
    "a trusted peer without the headers stays itself": Case(
        peer="127.0.0.1",
        expected_client="127.0.0.1",
    ),
    "a malformed True-Client-IP falls back to X-Forwarded-For": Case(
        peer="127.0.0.1",
        headers={"true-client-ip": "not-an-ip", "x-forwarded-for": "203.0.113.7"},
        expected_client="203.0.113.7",
    ),
    "without a client IP header, X-Forwarded-For is read from the right past trusted hops": Case(
        peer="10.0.0.5",
        headers={"x-forwarded-for": "198.51.100.1, 203.0.113.7, 10.0.0.9"},
        client_ip_header=None,
        trusted="10.0.0.0/8",
        expected_client="203.0.113.7",
    ),
    "an unknown scheme is ignored": Case(
        peer="127.0.0.1",
        headers={"x-forwarded-proto": "gopher"},
        expected_client="127.0.0.1",
    ),
}


@pytest.mark.parametrize("case", CASES.values(), ids=CASES.keys())
def test_the_client_comes_from_a_trusted_proxy_only(case: Case) -> None:
    seen: list[Scope] = []

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        seen.append(scope)

    async def receive() -> Message:
        return {"type": "http.request"}

    async def send(message: Message) -> None:
        return None

    middleware = ForwardedClientMiddleware(
        app, trusted_proxies=case.trusted, client_ip_header=case.client_ip_header
    )
    scope: Scope = {
        "type": "http",
        "scheme": "http",
        "client": (case.peer, 54321),
        "headers": [(k.encode(), v.encode()) for k, v in case.headers.items()],
    }

    asyncio.run(middleware(scope, receive, send))

    assert seen[0]["client"][0] == case.expected_client
    assert seen[0]["scheme"] == case.expected_scheme


@pytest.mark.parametrize(
    ("spec", "host", "trusted"),
    [
        ("127.0.0.1", "127.0.0.1", True),
        ("127.0.0.1", "10.0.0.1", False),
        ("10.0.0.0/8, 127.0.0.1", "10.236.26.156", True),
        ("*", "198.51.100.1", True),
        ("127.0.0.1", "not-an-ip", False),
    ],
)
def test_trusted_proxies_match_addresses_and_ranges(spec: str, host: str, trusted: bool) -> None:
    assert (host in TrustedProxies(spec)) is trusted
