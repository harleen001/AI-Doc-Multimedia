"""Redis-based rate limiting middleware."""
import time
import logging
from fastapi import Request, HTTPException, status

logger = logging.getLogger(__name__)

_redis_client = None


def get_redis():
    """Get or create Redis client."""
    global _redis_client
    if _redis_client is None:
        try:
            import redis
            from app.core.config import settings
            _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            _redis_client.ping()
        except Exception as e:
            logger.warning(f"Redis not available for rate limiting: {e}")
            _redis_client = None
    return _redis_client


async def rate_limit_check(request: Request, user_id: str, limit: int = 30, window: int = 60):
    """Check rate limit for a user. Raises 429 if exceeded."""
    redis = get_redis()
    if redis is None:
        return

    key = f"rate_limit:{user_id}:{int(time.time()) // window}"
    try:
        current = redis.incr(key)
        if current == 1:
            redis.expire(key, window)
        if current > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": str(window)},
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Rate limit check failed: {e}")
