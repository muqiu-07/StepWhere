"""In-process request guard for public deployments.

The middleware enforces a per-client token bucket and a global daily limit for
diagnosis/retry calls. Client addresses are immediately converted to salted
HMAC keys and never stored, logged, or returned in plaintext.
"""

from __future__ import annotations

import hmac
import ipaddress
import os
import re
import secrets
import threading
import time
from datetime import date
from typing import Callable

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


DEFAULT_RATE_LIMIT_PER_MIN = 30
DEFAULT_DAILY_DIAGNOSE_LIMIT = 1000
RATE_LIMIT_DETAIL = "请求过于频繁，请稍后再试。"
DAILY_LIMIT_DETAIL = "今日诊断次数已达上限，请明天再试。"
_DIAGNOSE_PATH = re.compile(r"^/api/attempts/[^/]+/(?:diagnose|retry)$")


def _configured_limit(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value >= 0 else default


def _parse_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    candidate = value.strip()
    if candidate.startswith("[") and "]" in candidate:
        candidate = candidate[1 : candidate.index("]")]
    try:
        return ipaddress.ip_address(candidate)
    except ValueError:
        return None


def _trusted_proxy_peer(peer: str) -> bool:
    parsed = _parse_ip(peer)
    return bool(parsed and (parsed.is_private or parsed.is_loopback))


def resolve_client_address(peer: str, forwarded_for: str | None) -> str:
    """Resolve a client address using XFF only from a private/loopback peer."""

    peer_ip = _parse_ip(peer)
    peer_value = str(peer_ip) if peer_ip is not None else peer.strip() or "unknown"
    if not _trusted_proxy_peer(peer_value) or not forwarded_for:
        return peer_value
    segments = [item.strip() for item in forwarded_for.split(",") if item.strip()]
    if not segments:
        return peer_value
    forwarded_ip = _parse_ip(segments[-1])
    return str(forwarded_ip) if forwarded_ip is not None else peer_value


def _forwarded_for_header(scope: Scope) -> str | None:
    values = [
        value.decode("latin-1")
        for name, value in scope.get("headers", ())
        if name.lower() == b"x-forwarded-for"
    ]
    return ", ".join(values) if values else None


class RequestGuard:
    """Lock-protected token buckets and daily diagnosis counter."""

    def __init__(
        self,
        *,
        rate_limit_per_min: int,
        daily_diagnose_limit: int,
        clock: Callable[[], float] = time.monotonic,
        today: Callable[[], date] = date.today,
        salt: bytes | None = None,
    ) -> None:
        self.rate_limit_per_min = rate_limit_per_min
        self.daily_diagnose_limit = daily_diagnose_limit
        self._clock = clock
        self._today = today
        self._salt = salt or secrets.token_bytes(32)
        self._lock = threading.Lock()
        self._buckets: dict[bytes, tuple[float, float]] = {}
        self._day = today()
        self._daily_count = 0

    def _client_key(self, address: str) -> bytes:
        return hmac.new(
            self._salt,
            address.encode("utf-8"),
            "sha256",
        ).digest()

    def _prune_full_buckets(self, now: float) -> None:
        if len(self._buckets) < 10_000 or self.rate_limit_per_min <= 0:
            return
        refill = self.rate_limit_per_min / 60.0
        capacity = float(self.rate_limit_per_min)
        for key, (tokens, last_seen) in list(self._buckets.items()):
            refilled = min(capacity, tokens + (now - last_seen) * refill)
            if refilled >= capacity:
                del self._buckets[key]

    def check(self, method: str, path: str, peer: str, forwarded_for: str | None) -> str | None:
        """Return a limit reason, or ``None`` when the request may proceed."""

        is_diagnose = method.upper() == "POST" and bool(_DIAGNOSE_PATH.fullmatch(path))
        address = resolve_client_address(peer, forwarded_for)
        client_key = self._client_key(address)
        now = self._clock()

        with self._lock:
            if is_diagnose and self.daily_diagnose_limit > 0:
                current_day = self._today()
                if current_day != self._day:
                    self._day = current_day
                    self._daily_count = 0
                if self._daily_count >= self.daily_diagnose_limit:
                    return "daily"
                self._daily_count += 1

            if self.rate_limit_per_min > 0:
                capacity = float(self.rate_limit_per_min)
                refill_per_second = self.rate_limit_per_min / 60.0
                tokens, last_seen = self._buckets.get(client_key, (capacity, now))
                tokens = min(
                    capacity,
                    tokens + (now - last_seen) * refill_per_second,
                )
                if tokens < 1.0:
                    self._buckets[client_key] = (tokens, now)
                    return "rate"
                self._buckets[client_key] = (tokens - 1.0, now)
                self._prune_full_buckets(now)
        return None


class RequestGuardMiddleware:
    """ASGI middleware with sanitized JSON 429 responses."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        rate_limit_per_min: int | None = None,
        daily_diagnose_limit: int | None = None,
    ) -> None:
        self.app = app
        self.guard = RequestGuard(
            rate_limit_per_min=(
                rate_limit_per_min
                if rate_limit_per_min is not None
                else _configured_limit(
                    "STEPWHERE_RATE_LIMIT_PER_MIN",
                    DEFAULT_RATE_LIMIT_PER_MIN,
                )
            ),
            daily_diagnose_limit=(
                daily_diagnose_limit
                if daily_diagnose_limit is not None
                else _configured_limit(
                    "STEPWHERE_DAILY_DIAGNOSE_LIMIT",
                    DEFAULT_DAILY_DIAGNOSE_LIMIT,
                )
            ),
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if (
            not path.startswith("/api/")
            or path in {"/api/health", "/health"}
        ):
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        peer = client[0] if client else "unknown"
        reason = self.guard.check(
            scope.get("method", "GET"),
            path,
            peer,
            _forwarded_for_header(scope),
        )
        if reason is None:
            await self.app(scope, receive, send)
            return

        detail = RATE_LIMIT_DETAIL if reason == "rate" else DAILY_LIMIT_DETAIL
        response = JSONResponse(status_code=429, content={"detail": detail})
        await response(scope, receive, send)
