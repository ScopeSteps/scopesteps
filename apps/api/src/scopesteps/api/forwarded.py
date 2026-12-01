"""Who the client is and which scheme it used, when a proxy stands in front of the API.

Behind a host's proxy the TCP peer is the proxy, so the client's address and scheme come from the
proxy's headers. They are believed only when the peer is one of the trusted proxies
(`FORWARDED_ALLOW_IPS`); a request from anywhere else keeps its own address, so a client cannot
pick one by sending the headers itself.

The address comes from `CLIENT_IP_HEADER` when it is set: on Render, `True-Client-IP`, which its
edge overwrites with the real client address. `X-Forwarded-For` is the fallback, read from the
right past the trusted proxies; on Render that would give the edge's own address, because the
edge's hop is not one of ours (ADR 0033).

The scope is changed in place, so uvicorn's access log shows the same address the app sees.
"""

from collections.abc import Iterable
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network, ip_address, ip_network

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

_SCHEMES = {"http": {"http", "https"}, "websocket": {"ws", "wss"}}
_WEBSOCKET_SCHEME = {"http": "ws", "https": "wss"}


class TrustedProxies:
    """Addresses and CIDR ranges, comma-separated; `*` trusts every peer."""

    def __init__(self, spec: str) -> None:
        entries = [entry.strip() for entry in spec.split(",") if entry.strip()]
        self.everyone = "*" in entries
        self.networks: list[IPv4Network | IPv6Network] = [
            ip_network(entry, strict=False) for entry in entries if entry != "*"
        ]

    def __contains__(self, host: str) -> bool:
        if self.everyone:
            return True
        address = _address(host)
        return address is not None and any(address in network for network in self.networks)


class ForwardedClientMiddleware:
    def __init__(
        self, app: ASGIApp, *, trusted_proxies: str, client_ip_header: str | None = None
    ) -> None:
        self.app = app
        self.trusted = TrustedProxies(trusted_proxies)
        self.client_ip_header = client_ip_header.lower() if client_ip_header else None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in _SCHEMES and _peer(scope) in self.trusted:
            headers = Headers(scope=scope)
            scheme = _forwarded_scheme(headers.get("x-forwarded-proto"), scope["type"])
            if scheme is not None:
                scope["scheme"] = scheme
            client = self._client(headers)
            if client is not None:
                scope["client"] = (client, 0)
        await self.app(scope, receive, send)

    def _client(self, headers: Headers) -> str | None:
        if self.client_ip_header is not None:
            named = _address(headers.get(self.client_ip_header, ""))
            if named is not None:
                return str(named)
        return _rightmost_untrusted(headers.get("x-forwarded-for", ""), self.trusted)


def _peer(scope: Scope) -> str:
    client = scope.get("client")
    return client[0] if client else ""


def _forwarded_scheme(value: str | None, scope_type: str) -> str | None:
    if not value:
        return None
    scheme = value.split(",")[-1].strip().lower()
    if scope_type == "websocket":
        scheme = _WEBSOCKET_SCHEME.get(scheme, scheme)
    return scheme if scheme in _SCHEMES[scope_type] else None


def _rightmost_untrusted(value: str, trusted: TrustedProxies) -> str | None:
    """The address the nearest untrusted hop reported: each proxy appends the peer it saw, so the
    entries right of it were added by our proxies, and the ones left of it by the client."""
    hops: Iterable[str] = reversed([hop.strip() for hop in value.split(",") if hop.strip()])
    for hop in hops:
        address = _address(hop)
        if address is None:
            return None
        if str(address) not in trusted:
            return str(address)
    return None


def _address(value: str) -> IPv4Address | IPv6Address | None:
    try:
        return ip_address(value.strip())
    except ValueError:
        return None
