import time
from collections import OrderedDict, deque
from collections.abc import Callable
from ipaddress import ip_address
from threading import Lock

from fastapi import HTTPException, Request

from config.settings import settings


class RateLimiter:
    """Sliding window per client, shared by the worker's request threads."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        *,
        trust_azure_ingress: bool = False,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._trust_azure_ingress = trust_azure_ingress
        self._lock = Lock()
        self._hits: OrderedDict[str, deque[float]] = OrderedDict()

    def _client_key(self, request: Request) -> str:
        if self._trust_azure_ingress:
            chain = request.headers.getlist("x-forwarded-for")
            if chain:
                try:
                    return str(ip_address(chain[-1].rsplit(",", 1)[-1].strip()))
                except ValueError:
                    pass
        return request.client.host if request.client else "unknown"

    def __call__(self, request: Request) -> None:
        key = self._client_key(request)
        with self._lock:
            self._record(key, self._clock())

    def _record(self, key: str, now: float) -> None:
        cutoff = now - self._window_seconds
        while self._hits and next(iter(self._hits.values()))[-1] <= cutoff:
            self._hits.popitem(last=False)

        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= cutoff:
            hits.popleft()

        if len(hits) >= self._max_requests:
            retry_after = max(0.0, self._window_seconds - (now - hits[0]))
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please slow down and try again shortly.",
                headers={"Retry-After": str(int(retry_after) + 1)},
            )

        hits.append(now)
        self._hits.move_to_end(key)


def _build_chat_rate_limiter() -> RateLimiter:
    return RateLimiter(
        max_requests=settings.chat_rate_limit_requests,
        window_seconds=settings.chat_rate_limit_window_seconds,
        trust_azure_ingress=settings.trust_azure_ingress,
    )


chat_rate_limiter = _build_chat_rate_limiter()
