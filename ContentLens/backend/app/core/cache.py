import json
import redis.asyncio as redis
from typing import Optional
from app.core.config import get_settings

settings = get_settings()


class CacheManager:
    def __init__(self):
        self.redis = redis.from_url(settings.redis_url, decode_responses=True)
    
    async def get(self, key: str) -> Optional[dict]:
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set(self, key: str, value: dict, ttl: int = None):
        ttl = ttl or settings.cache_ttl
        await self.redis.setex(key, ttl, json.dumps(value, ensure_ascii=False))
    
    async def delete(self, key: str):
        await self.redis.delete(key)
    
    async def exists(self, key: str) -> bool:
        return await self.redis.exists(key) > 0
    
    async def incr(self, key: str, amount: int = 1) -> int:
        return await self.redis.incrby(key, amount)
    
    async def expire(self, key: str, ttl: int):
        await self.redis.expire(key, ttl)
    
    async def close(self):
        await self.redis.close()


cache = CacheManager()


def get_cache() -> CacheManager:
    return cache
