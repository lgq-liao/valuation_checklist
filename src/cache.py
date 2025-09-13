from __future__ import annotations

import hashlib
import pickle
import time
from pathlib import Path

CACHE_DIR = Path(__file__).parents[1] / ".cache"
DEFAULT_TTL = 3600  # 1 hour


def _get_cache_path(key: str) -> Path:
    """Generates a file path for a given cache key."""
    CACHE_DIR.mkdir(exist_ok=True)
    # Hash the key to create a valid and unique filename
    filename = hashlib.md5(key.encode()).hexdigest()
    return CACHE_DIR / filename


def get_from_cache(key: str) -> dict | None:
    """
    Retrieves an item from the filesystem cache if it exists and is not expired.
    """
    cache_path = _get_cache_path(key)
    if not cache_path.exists():
        return None

    with open(cache_path, "rb") as f:
        cached_data = pickle.load(f)

    if time.time() > cached_data["expires_at"]:
        # Cache has expired, remove the file
        cache_path.unlink()
        return None

    return cached_data["data"]


def set_to_cache(key: str, data: dict, ttl_seconds: int = DEFAULT_TTL):
    """Saves an item to the filesystem cache with a TTL."""
    cache_path = _get_cache_path(key)
    expires_at = time.time() + ttl_seconds
    cached_data = {"data": data, "expires_at": expires_at}
    with open(cache_path, "wb") as f:
        pickle.dump(cached_data, f)