"""
Security middleware: rate limiting, CSRF protection, security headers.
"""
import asyncio
import time
import logging
from collections import defaultdict, deque
from typing import Callable
from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.config import settings

logger = logging.getLogger(__name__)


class _RateLimiter:
    """Async in-memory sliding window rate limiter. Single-instance safe."""

    def __init__(self, max_requests: int, window_seconds: int):
        self._max = max_requests
        self._window = window_seconds
        self._lock = asyncio.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    async def check(self, key: str) -> bool:
        """Returns True if request is allowed, False if rate-limited."""
        now = time.monotonic()
        async with self._lock:
            if len(self._buckets) > 10_000:  # forget addresses that went quiet
                self._buckets = defaultdict(deque, {k: q for k, q in self._buckets.items() if q and q[-1] > now - self._window})
            dq = self._buckets[key]
            cutoff = now - self._window
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self._max:
                return False
            dq.append(now)
            return True


# 10 login attempts per minute per IP
_login_limiter = _RateLimiter(max_requests=10, window_seconds=60)
# Submitting, uploading and tracking. A whole plant can share one address, so not too low.
_public_limiter = _RateLimiter(max_requests=30, window_seconds=60)
# All visitors reach Render through a few Vercel addresses, so one of those may do much more.
# It also stops somebody who calls Render directly and makes up a new visitor every time.
_sender_limiter = _RateLimiter(max_requests=200, window_seconds=60)


async def _allowed(limiter: _RateLimiter, kind: str, request: Request) -> bool:
    visitor = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    direct = request.client.host if request.client else "unknown"
    sender = request.headers.get("cf-connecting-ip") or visitor or direct
    return await limiter.check(f"{kind}:{visitor or sender}") and await _sender_limiter.check(f"{kind}:{sender}")


async def rate_limit_login(request: Request):
    if not await _allowed(_login_limiter, "login", request):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait before trying again.",
        )


async def rate_limit_public(request: Request):
    if not await _allowed(_public_limiter, request.url.path.split("/")[2], request):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait a minute and try again.",
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to every response."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"  # answers are personal, so nobody on the way may keep them
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.IS_PRODUCTION:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


_CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    Validate Origin header on state-mutating requests.
    Needed because SameSite=None cookies don't prevent CSRF on cross-origin deploys.
    """

    def __init__(self, app, allowed_origins: set[str]):
        super().__init__(app)
        self._allowed = allowed_origins

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.method not in _CSRF_SAFE_METHODS:
            origin = request.headers.get("origin")
            if origin and origin not in self._allowed:
                logger.warning("CSRF blocked: origin=%s path=%s", origin, request.url.path)
                return Response(
                    content='{"detail":"Forbidden: invalid origin"}',
                    status_code=403,
                    media_type="application/json",
                )
        return await call_next(request)
