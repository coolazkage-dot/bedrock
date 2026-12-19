"""Small process-local throttle for sensitive public auth endpoints.

This is a first layer for the single-worker pilot deployment, not a distributed
rate limiter. Replace with shared Redis/Key Value throttling before scaling out.
"""
from collections import defaultdict, deque
from hashlib import sha256
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

_events = defaultdict(deque)
_lock = Lock()


def enforce_rate_limit(request: Request, action: str, subject: str, limit: int, window_seconds: int,
                        ip_limit: int = 100) -> None:
    client_ip = request.client.host if request.client else "unknown"
    # Hash account identifiers so the in-memory limiter never stores raw emails/usernames.
    identity = sha256((subject or "unknown").strip().lower().encode("utf-8")).hexdigest()
    now = monotonic()
    limits = ((f"{action}:ip:{client_ip}", ip_limit), (f"{action}:subject:{identity}", limit))
    with _lock:
        for key, max_attempts in limits:
            bucket = _events[key]
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= max_attempts:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Too many attempts. Please wait before trying again.",
                    headers={"Retry-After": str(retry_after)},
                )
        for key, _max_attempts in limits:
            _events[key].append(now)
        # Prevent unbounded stale-key accumulation in a long-running process.
        if len(_events) > 10000:
            expired = [key for key, bucket in _events.items() if not bucket or now - bucket[-1] > 3600]
            for key in expired:
                _events.pop(key, None)


def reset_rate_limits_for_tests() -> None:
    with _lock:
        _events.clear()
