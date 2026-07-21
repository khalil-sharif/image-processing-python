"""Lightweight job-tracking helpers backed by Redis.

The batch endpoints primarily rely on Celery's own result backend; these
helpers offer a simple, human-readable job registry for status dashboards.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from src.core.redis_client import get_redis

_JOB_PREFIX = "job:"
_JOB_TTL_SECONDS = 3600


@dataclass
class Job:
    id: str
    status: str = "queued"  # queued | processing | done | failed
    total: int = 0
    done: int = 0
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def save_job(job: Job) -> None:
    """Persist a job snapshot with a TTL."""
    r = get_redis()
    r.set(_JOB_PREFIX + job.id, json.dumps(job.to_dict()), ex=_JOB_TTL_SECONDS)


def load_job(job_id: str) -> Job | None:
    """Load a job snapshot, or None if it has expired / never existed."""
    r = get_redis()
    raw = r.get(_JOB_PREFIX + job_id)
    if raw is None:
        return None
    return Job(**json.loads(raw))
