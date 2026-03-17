import json
from typing import Any

import redis

from app.core.config import settings

redis_client = redis.from_url(settings.redis_url, decode_responses=True)
JOBS_KEY = 'tenantflow:jobs'


def enqueue_job(payload: dict[str, Any]) -> None:
    redis_client.rpush(JOBS_KEY, json.dumps(payload))
