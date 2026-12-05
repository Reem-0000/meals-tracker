"""Lightweight sliding-window rate limiter for authentication endpoints."""

from __future__ import annotations

import time
from collections import deque

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory per-client-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int, enabled: bool = True) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.enabled = enabled
        self._hits: dict[str, deque[float]] = {}

    def check(self, key: str) -> None:
        """Record a request for `key` and raise HTTP 429 if limit is exceeded."""
        if not self.enabled:
            return

        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._hits.setdefault(key, deque())

        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(bucket[0] + self.window_seconds - now))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Please wait and try again.",
                headers={"Retry-After": str(retry_after)},
            )

        bucket.append(now)

        # Opportunistically prune empty buckets to prevent unbounded growth
        if len(self._hits) > 2048:
            stale = [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]
            for k in stale:
                self._hits.pop(k, None)


def client_ip_from_request(request: Request, *, trust_proxy_headers: bool = False) -> str:
    """Extract client IP for rate limiting; only trust X-Forwarded-For behind a known proxy."""
    if trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
