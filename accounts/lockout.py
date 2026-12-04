"""Temporary lockout after repeated failed sign-ins for one email address."""
from django.core.cache import cache

from system.conf import amp


def _key(email):
    return f"login-fail:{(email or '').strip().lower()}"


def is_locked(email):
    return cache.get(_key(email), 0) >= amp()["LOGIN_MAX_ATTEMPTS"]


def record_failure(email):
    key, minutes = _key(email), amp()["LOGIN_LOCKOUT_MINUTES"]
    count = cache.get(key, 0) + 1
    cache.set(key, count, minutes * 60)
    return count


def clear(email):
    cache.delete(_key(email))
