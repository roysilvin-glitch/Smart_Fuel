"""
Caching layer using Redis (production) or an in-memory dictionary (fallback/dev).
"""

import json
import logging
from typing import Any, Optional
from datetime import timedelta

import redis

from app.config import settings

logger = logging.getLogger("app.cache")

class CacheLayer:
    def __init__(self):
        self.use_redis = bool(settings.redis_url)
        self.redis_client = None
        self._memory_cache = {}
        
        if self.use_redis:
            try:
                self.redis_client = redis.from_url(
                    settings.redis_url, 
                    decode_responses=True
                )
                # Test connection
                self.redis_client.ping()
                logger.info("Redis cache initialized successfully.")
            except Exception as e:
                logger.warning(f"Failed to connect to Redis. Falling back to in-memory cache. Error: {e}")
                self.use_redis = False

    def get(self, key: str) -> Optional[Any]:
        if self.use_redis:
            try:
                val = self.redis_client.get(key)
                return json.loads(val) if val else None
            except Exception:
                return None
        else:
            return self._memory_cache.get(key)

    def set(self, key: str, value: Any, expire_seconds: int = 3600) -> bool:
        if self.use_redis:
            try:
                val_str = json.dumps(value)
                return self.redis_client.setex(key, timedelta(seconds=expire_seconds), val_str)
            except Exception:
                return False
        else:
            # Simple in-memory cache doesn't handle TTL in this basic implementation
            # It just stores the value. For production, Redis is required for TTL.
            self._memory_cache[key] = value
            return True

    def delete(self, key: str) -> bool:
        if self.use_redis:
            try:
                return bool(self.redis_client.delete(key))
            except Exception:
                return False
        else:
            if key in self._memory_cache:
                del self._memory_cache[key]
                return True
            return False

    def clear_namespace(self, namespace: str) -> None:
        """Clear all keys starting with a specific namespace (e.g., 'prices:')."""
        if self.use_redis:
            try:
                keys = self.redis_client.keys(f"{namespace}*")
                if keys:
                    self.redis_client.delete(*keys)
            except Exception:
                pass
        else:
            keys_to_delete = [k for k in self._memory_cache.keys() if k.startswith(namespace)]
            for k in keys_to_delete:
                del self._memory_cache[k]


# Global cache instance
cache = CacheLayer()
