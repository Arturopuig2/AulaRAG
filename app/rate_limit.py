from collections import defaultdict, deque
import threading
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class RateLimiter:
    """Limitador de peticiones por IP en ventana deslizante para endpoints sensibles."""

    def __init__(self, max_requests: int, window_seconds: int, scope: str):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.scope = scope
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        if request.client and request.client.host:
            return request.client.host
        return "unknown"

    def __call__(self, request: Request) -> None:
        key = f"{self.scope}:{self._client_ip(request)}"
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            if len(self._hits) > 2000:
                stale_keys = [
                    k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff
                ]
                for k in stale_keys:
                    del self._hits[k]

            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Demasiadas peticiones seguidas. Espera unos segundos e inténtalo de nuevo.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)


limit_auth_login = RateLimiter(max_requests=10, window_seconds=60, scope="auth_login")
limit_auth_register = RateLimiter(max_requests=5, window_seconds=300, scope="auth_register")
limit_auth_forgot = RateLimiter(max_requests=5, window_seconds=300, scope="auth_forgot")
limit_license_activate = RateLimiter(max_requests=10, window_seconds=300, scope="license_activate")
limit_ai_requests = RateLimiter(max_requests=25, window_seconds=60, scope="ai_requests")
