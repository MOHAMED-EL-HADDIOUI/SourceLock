"""Test rate limiter behavior across multiple processes/instances."""

import pytest
import time
from unittest.mock import MagicMock, patch
from src.rate_limit import RateLimitMiddleware


def test_rate_limiter_is_process_local():
    """SECURITY TEST: Verify rate limiter is per-process, not distributed."""
    # Create two separate middleware instances (simulating different workers)
    middleware1 = RateLimitMiddleware(MagicMock())
    middleware2 = RateLimitMiddleware(MagicMock())

    # Each instance has its own _requests dict
    assert middleware1._requests is not middleware2._requests

    # Add requests to instance 1
    middleware1._requests["192.168.1.1:/search"] = [time.time()]

    # Instance 2 doesn't see it
    assert "192.168.1.1:/search" not in middleware2._requests

    # This proves the rate limiter is NOT distributed-safe


def test_rate_limiter_bypassed_by_restart():
    """SECURITY TEST: Rate limits reset when process restarts."""
    middleware = RateLimitMiddleware(MagicMock())

    # Fill up rate limit
    now = time.time()
    middleware._requests["192.168.1.1:/search"] = [now] * 100

    # Simulate process restart - new instance
    middleware_after_restart = RateLimitMiddleware(MagicMock())

    # Rate limit is gone
    assert "192.168.1.1:/search" not in middleware_after_restart._requests


def test_rate_limiter_per_pod_not_global():
    """DOCUMENTATION TEST: Verify limitation is documented."""
    # This test exists to document that in K8s with 3 replicas,
    # each pod allows 100 req/min independently.
    # Total cluster allows 300 req/min, not 100 req/min.

    # This is a KNOWN LIMITATION that should be documented.
    pass
