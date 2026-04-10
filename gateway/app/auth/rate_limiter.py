import time
import asyncio
from collections import defaultdict
from typing import Optional


class InMemoryRateLimiter:
    """Sliding window rate limiter.
    In production, replace with Redis-based implementation."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def is_allowed(self, key: str) -> tuple[bool, dict]:
        async with self._lock:
            now = time.time()
            window_start = now - self.window_seconds

            # Clean old entries
            self._requests[key] = [
                t for t in self._requests[key] if t > window_start
            ]

            current_count = len(self._requests[key])
            remaining = max(0, self.max_requests - current_count)

            if current_count >= self.max_requests:
                retry_after = self._requests[key][0] + self.window_seconds - now
                return False, {
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(self._requests[key][0] + self.window_seconds)),
                    "Retry-After": str(int(retry_after) + 1),
                }

            self._requests[key].append(now)
            return True, {
                "X-RateLimit-Limit": str(self.max_requests),
                "X-RateLimit-Remaining": str(remaining - 1),
                "X-RateLimit-Reset": str(int(now + self.window_seconds)),
            }


rate_limiter = InMemoryRateLimiter(max_requests=100, window_seconds=60)
