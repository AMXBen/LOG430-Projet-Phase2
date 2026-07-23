"""Cache Redis pour consultation catalogue (ADR perf)."""

from __future__ import annotations

import json
import os
from typing import Any

import redis

_redis: redis.Redis | None = None
TTL = int(os.getenv("CACHE_TTL_SECONDS", "300"))


def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    return _redis


def cache_get(key: str) -> Any | None:
    try:
        raw = get_redis().get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def cache_set(key: str, value: Any) -> None:
    try:
        get_redis().setex(key, TTL, json.dumps(value, default=str))
    except Exception:
        pass
