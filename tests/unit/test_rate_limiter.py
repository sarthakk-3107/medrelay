import pytest
import asyncio
from gateway.app.auth.rate_limiter import InMemoryRateLimiter


class TestRateLimiter:

    @pytest.mark.asyncio
    async def test_allows_under_limit(self):
        limiter = InMemoryRateLimiter(max_requests=5, window_seconds=60)
        for _ in range(5):
            allowed, headers = await limiter.is_allowed("user1")
            assert allowed is True

    @pytest.mark.asyncio
    async def test_blocks_over_limit(self):
        limiter = InMemoryRateLimiter(max_requests=3, window_seconds=60)
        for _ in range(3):
            allowed, _ = await limiter.is_allowed("user1")
            assert allowed is True

        allowed, headers = await limiter.is_allowed("user1")
        assert allowed is False
        assert "Retry-After" in headers

    @pytest.mark.asyncio
    async def test_separate_keys(self):
        limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)
        allowed1, _ = await limiter.is_allowed("user1")
        allowed2, _ = await limiter.is_allowed("user2")
        assert allowed1 is True
        assert allowed2 is True

    @pytest.mark.asyncio
    async def test_headers_present(self):
        limiter = InMemoryRateLimiter(max_requests=10, window_seconds=60)
        allowed, headers = await limiter.is_allowed("user1")
        assert "X-RateLimit-Limit" in headers
        assert "X-RateLimit-Remaining" in headers
        assert "X-RateLimit-Reset" in headers
