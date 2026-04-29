from fastapi import HTTPException, Request, status
from redis import Redis
from redis.exceptions import RedisError

from backend.core.config import get_settings

settings = get_settings()
redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


def enforce_rate_limit(request: Request, scope: str) -> None:
    ip = request.client.host if request.client else "unknown"
    key = f"ratelimit:{scope}:{ip}"
    try:
        current = redis_client.incr(key)
        if current == 1:
            redis_client.expire(key, 60)
        if current > settings.rate_limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )
    except RedisError:
        # Fail-open policy to preserve API availability if limiter backend is down.
        return
