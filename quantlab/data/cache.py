"""Tiny on-disk cache so you don't hammer the data APIs while iterating.

Keys are hashed; values are pandas objects stored as parquet. Fetches older
than ``CACHE_TTL_HOURS`` are treated as stale and ignored.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Optional

import pandas as pd

from ..config import CACHE_DIR, CACHE_TTL_HOURS


def _key(*parts: object) -> str:
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _path(key: str) -> Path:
    return CACHE_DIR / f"{key}.parquet"


def load(*parts: object, ttl_hours: float = CACHE_TTL_HOURS) -> Optional[pd.DataFrame]:
    """Return a cached frame if present and fresh, else ``None``."""
    p = _path(_key(*parts))
    if not p.exists():
        return None
    age_hours = (time.time() - p.stat().st_mtime) / 3600.0
    if age_hours > ttl_hours:
        return None
    try:
        return pd.read_parquet(p)
    except Exception:
        return None


def save(df: pd.DataFrame, *parts: object) -> None:
    """Persist a frame. Failures are swallowed (cache is best-effort)."""
    if df is None or df.empty:
        return
    try:
        df.to_parquet(_path(_key(*parts)))
    except Exception:
        pass


def clear() -> int:
    """Delete all cached files; returns the count removed."""
    n = 0
    for f in CACHE_DIR.glob("*.parquet"):
        f.unlink()
        n += 1
    return n
