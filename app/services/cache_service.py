from __future__ import annotations

import json
import logging
from typing import Any, Optional

import redis.asyncio as redis
from redis.exceptions import RedisError

from app.config.settings import settings

logger = logging.getLogger(__name__)


class ValkeyCacheService:
    def __init__(self) -> None:
        self.redis_client: Optional[redis.Redis] = None

    async def connect(self) -> None:
        try:
            self.redis_client = redis.from_url(
                settings.VALKEY_URL,
                encoding="utf-8",
                decode_responses=True,
            )
            await self.redis_client.ping()
            logger.info("Connected to Valkey server successfully.")
        except Exception as e:
            logger.warning("Failed to connect to Valkey at %s: %s", settings.VALKEY_URL, e)

    async def disconnect(self) -> None:
        if self.redis_client:
            try:
                await self.redis_client.aclose()
                logger.info("Valkey connection closed.")
            except Exception as e:
                logger.warning("Error closing Valkey connection: %s", e)
            finally:
                self.redis_client = None

    async def get(self, key: str) -> Optional[Any]:
        if not self.redis_client:
            return None
        try:
            val = await self.redis_client.get(key)
            if val is not None:
                logger.info("Cache HIT for key '%s': %s", key, val)
                return json.loads(val)
            return None
        except (RedisError, json.JSONDecodeError, Exception) as e:
            logger.warning("Cache GET failed for key '%s': %s", key, e)
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        if not self.redis_client:
            return False
        try:
            expire = ttl if ttl is not None else settings.CACHE_DEFAULT_TTL
            serialized = json.dumps(value)
            await self.redis_client.set(key, serialized, ex=expire)
            logger.info("Cache SET for key '%s': %s", key, value)
            return True
        except (RedisError, TypeError, Exception) as e:
            logger.warning("Cache SET failed for key '%s': %s", key, e)
            return False

    async def delete(self, key: str) -> bool:
        if not self.redis_client:
            return False
        try:
            await self.redis_client.delete(key)
            logger.info("Cache DELETE for key '%s'", key)
            return True
        except (RedisError, Exception) as e:
            logger.warning("Cache DELETE failed for key '%s': %s", key, e)
            return False

    async def delete_pattern(self, pattern: str) -> int:
        if not self.redis_client:
            return 0
        try:
            deleted_count = 0
            keys: list[str] = []
            async for key in self.redis_client.scan_iter(match=pattern):
                keys.append(key)
                if len(keys) >= 100:
                    deleted_count += await self.redis_client.delete(*keys)
                    keys = []
            if keys:
                deleted_count += await self.redis_client.delete(*keys)
            logger.info("Invalidated %d cache keys matching pattern '%s'", deleted_count, pattern)
            return deleted_count
        except (RedisError, Exception) as e:
            logger.warning("Cache delete_pattern failed for pattern '%s': %s", pattern, e)
            return 0

    async def invalidate_products(self) -> int:
        return await self.delete_pattern("products:*")

    async def invalidate_customers(self) -> int:
        return await self.delete_pattern("customers:*")


cache_service = ValkeyCacheService()
