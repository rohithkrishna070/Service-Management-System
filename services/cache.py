import time

_cache = {}


def get_cached(key, ttl_seconds, loader_fn):
    now = time.time()
    entry = _cache.get(key)
    if entry and (now - entry["ts"]) < ttl_seconds:
        return entry["value"]
    value = loader_fn()
    _cache[key] = {"value": value, "ts": now}
    return value


def invalidate_cache(key):
    _cache.pop(key, None)