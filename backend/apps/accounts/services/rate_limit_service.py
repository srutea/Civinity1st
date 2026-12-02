from django.core.cache import cache


class RateLimitExceededError(Exception):
    """Raised when an IP, phone, or reference exceeds configured rate limits."""

    def __init__(self, message: str = "Too many requests. Please try again later.") -> None:
        super().__init__(message)
        self.message = message


def get_client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


def enforce_rate_limit(scope: str, identifier: str, limit: int, window_seconds: int) -> None:
    """Increment and enforce a rate limit bucket in Django cache / Redis."""
    if not identifier:
        return
    cache_key = f"rl:{scope}:{identifier}"
    added = cache.add(cache_key, 1, timeout=window_seconds)
    if added:
        return
    try:
        current = cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, timeout=window_seconds)
        current = 1
    if current > limit:
        raise RateLimitExceededError(
            "Too many attempts detected. Please wait before trying again."
        )
