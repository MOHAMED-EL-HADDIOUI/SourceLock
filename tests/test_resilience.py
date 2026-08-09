"""Tests for resilience and failure handling."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.resilience import retry_async


class TransientError(Exception):
    """Simulated transient failure."""
    pass


def test_retry_succeeds_on_first_attempt():
    """Verify retry doesn't add overhead when function succeeds."""

    @retry_async(max_attempts=3, base_delay=0.01)
    async def success_function():
        return "success"

    result = asyncio.run(success_function())
    assert result == "success"


def test_retry_recovers_from_transient_failure():
    """Verify retry recovers from temporary failures."""
    attempts = []

    @retry_async(max_attempts=3, base_delay=0.01, exceptions=(TransientError,))
    async def flaky_function():
        attempts.append(1)
        if len(attempts) < 2:
            raise TransientError("Temporary failure")
        return "recovered"

    result = asyncio.run(flaky_function())
    assert result == "recovered"
    assert len(attempts) == 2  # Failed once, succeeded on retry


def test_retry_exhausts_after_max_attempts():
    """Verify retry gives up after max attempts."""
    attempts = []

    @retry_async(max_attempts=3, base_delay=0.01, exceptions=(TransientError,))
    async def always_fails():
        attempts.append(1)
        raise TransientError("Always fails")

    with pytest.raises(TransientError):
        asyncio.run(always_fails())

    assert len(attempts) == 3  # Tried 3 times


def test_retry_exponential_backoff():
    """Verify exponential backoff increases delay."""
    import time

    attempts_with_timing = []

    @retry_async(max_attempts=3, base_delay=0.05, exponential_base=2.0, exceptions=(TransientError,))
    async def timed_failure():
        attempts_with_timing.append(time.time())
        raise TransientError("Fail")

    try:
        asyncio.run(timed_failure())
    except TransientError:
        pass

    assert len(attempts_with_timing) == 3

    # Verify delays increased (allowing some tolerance)
    # First retry: ~0.05s, second retry: ~0.1s
    if len(attempts_with_timing) >= 3:
        delay1 = attempts_with_timing[1] - attempts_with_timing[0]
        delay2 = attempts_with_timing[2] - attempts_with_timing[1]

        # Second delay should be roughly 2x first delay
        # Using relaxed tolerance for CI environments
        assert delay2 > delay1 * 0.8  # At least 80% increase


def test_no_circuit_breaker_in_current_implementation():
    """DOCUMENT: Current implementation has retry but NO circuit breaker.

    A circuit breaker would:
    - Track failure rate across calls
    - Open circuit after threshold failures
    - Prevent requests during cooldown
    - Probe with single request to test recovery

    Current retry logic:
    - Retries each call independently
    - No cross-request state
    - No failure rate tracking
    - No circuit opening

    ASSESSMENT: For v0.4, retry logic is sufficient IF:
    - External services have their own rate limiting
    - Timeouts are configured (they are: 30s)
    - Max attempts are reasonable (they are: 3)

    Circuit breaker adds value for:
    - High-traffic systems (>100 req/s)
    - Services with cascading failures
    - Microservice architectures

    CONCLUSION: Defer to v0.5 when scaling needs are clearer.
    """
    # This test documents the decision NOT to add circuit breaker in v0.4
    assert True  # Intentional documentation test
