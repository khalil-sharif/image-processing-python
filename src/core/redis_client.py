"""Shared Redis connection used for rate limiting and job tracking."""
from __future__ import annotations

from functools import lru_cache

import redis

from src.config import settings


@lru_cache
def get_redis() -> redis.Redis:
    """Return a cached Redis client.

    ``decode_responses=True`` keeps the rate-limit / job-tracking code working
    with plain strings. It is safe because we never store binary blobs here.
    """
    return redis.Redis.from_url(settings.redis_url, decode_responses=True)
