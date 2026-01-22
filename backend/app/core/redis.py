"""
Redis client for job queue management and caching.
"""

import json
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime

import redis

from .settings import get_settings

logger = logging.getLogger(__name__)

_redis_client: Optional[redis.Redis] = None


def get_redis() -> redis.Redis:
    """Get or create the Redis client."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = redis.from_url(
            settings.redis_url,
            decode_responses=True,
            retry_on_timeout=True,
        )
    return _redis_client


def check_redis_connection() -> bool:
    """Check if Redis is reachable."""
    try:
        client = get_redis()
        return client.ping()
    except Exception as e:
        logger.error(f"Redis connection failed: {e}")
        return False


class JobQueue:
    """Redis-backed job queue for pipeline execution."""

    QUEUE_KEY = "sudopod:jobs:queue"
    ACTIVE_KEY = "sudopod:jobs:active"
    STATUS_PREFIX = "sudopod:job:"
    RESULT_PREFIX = "sudopod:result:"

    def __init__(self):
        self.redis = get_redis()

    def enqueue(self, job_id: str, job_data: Dict[str, Any]) -> bool:
        """Add a job to the queue."""
        try:
            job_data["queued_at"] = datetime.utcnow().isoformat()
            job_data["status"] = "queued"
            self.redis.hset(f"{self.STATUS_PREFIX}{job_id}", mapping={
                "data": json.dumps(job_data, default=str),
                "status": "queued",
                "queued_at": datetime.utcnow().isoformat(),
            })
            self.redis.rpush(self.QUEUE_KEY, job_id)
            logger.info(f"Job {job_id} enqueued")
            return True
        except Exception as e:
            logger.error(f"Failed to enqueue job {job_id}: {e}")
            return False

    def dequeue(self) -> Optional[str]:
        """Get next job from the queue."""
        try:
            job_id = self.redis.lpop(self.QUEUE_KEY)
            if job_id:
                self.redis.sadd(self.ACTIVE_KEY, job_id)
                self.update_status(job_id, "running")
            return job_id
        except Exception as e:
            logger.error(f"Failed to dequeue: {e}")
            return None

    def update_status(self, job_id: str, status: str, **extra):
        """Update job status in Redis."""
        try:
            updates = {"status": status, "updated_at": datetime.utcnow().isoformat()}
            updates.update(extra)
            self.redis.hset(f"{self.STATUS_PREFIX}{job_id}", mapping={
                k: json.dumps(v, default=str) if isinstance(v, (dict, list)) else str(v)
                for k, v in updates.items()
            })
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")

    def update_progress(self, job_id: str, stage: str, progress: float, table_statuses: Optional[Dict] = None):
        """Update job progress in Redis."""
        try:
            self.redis.hset(f"{self.STATUS_PREFIX}{job_id}", mapping={
                "current_stage": stage,
                "progress": str(progress),
                "updated_at": datetime.utcnow().isoformat(),
            })
            if table_statuses:
                self.redis.hset(f"{self.STATUS_PREFIX}{job_id}",
                                "table_statuses", json.dumps(table_statuses, default=str))
        except Exception as e:
            logger.error(f"Failed to update progress: {e}")

    def complete(self, job_id: str, result: Optional[Dict] = None):
        """Mark job as complete."""
        self.redis.srem(self.ACTIVE_KEY, job_id)
        self.update_status(job_id, "completed")
        if result:
            self.redis.set(
                f"{self.RESULT_PREFIX}{job_id}",
                json.dumps(result, default=str),
                ex=86400 * 7,  # Keep results for 7 days
            )

    def fail(self, job_id: str, error: str):
        """Mark job as failed."""
        self.redis.srem(self.ACTIVE_KEY, job_id)
        self.update_status(job_id, "failed", error=error)

    def get_status(self, job_id: str) -> Optional[Dict]:
        """Get job status from Redis."""
        try:
            data = self.redis.hgetall(f"{self.STATUS_PREFIX}{job_id}")
            if not data:
                return None
            return data
        except Exception as e:
            logger.error(f"Failed to get job status: {e}")
            return None

    def get_result(self, job_id: str) -> Optional[Dict]:
        """Get job result from Redis."""
        try:
            result = self.redis.get(f"{self.RESULT_PREFIX}{job_id}")
            return json.loads(result) if result else None
        except Exception as e:
            logger.error(f"Failed to get job result: {e}")
            return None

    def get_queue_length(self) -> int:
        """Get number of jobs in queue."""
        return self.redis.llen(self.QUEUE_KEY)

    def get_active_count(self) -> int:
        """Get number of active jobs."""
        return self.redis.scard(self.ACTIVE_KEY)


class CacheManager:
    """Redis-backed cache for frequently accessed data."""

    PREFIX = "sudopod:cache:"
    DEFAULT_TTL = 300  # 5 minutes

    def __init__(self):
        self.redis = get_redis()

    def get(self, key: str) -> Optional[Any]:
        """Get cached value."""
        try:
            value = self.redis.get(f"{self.PREFIX}{key}")
            return json.loads(value) if value else None
        except Exception:
            return None

    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL):
        """Set cached value with TTL."""
        try:
            self.redis.set(f"{self.PREFIX}{key}", json.dumps(value, default=str), ex=ttl)
        except Exception as e:
            logger.error(f"Cache set failed: {e}")

    def delete(self, key: str):
        """Delete cached value."""
        self.redis.delete(f"{self.PREFIX}{key}")

    def invalidate_source(self, source_id: str):
        """Invalidate all cache entries for a source."""
        pattern = f"{self.PREFIX}source:{source_id}:*"
        for key in self.redis.scan_iter(match=pattern):
            self.redis.delete(key)
