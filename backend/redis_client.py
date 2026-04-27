"""
redis_client.py — Returns a Redis client.

Priority:
  1. Real Redis server (if REDIS_HOST is reachable)
  2. fakeredis (in-process, zero install) — perfect for local dev / demo

Usage:
    from backend.redis_client import get_redis
    r = get_redis()
"""
import logging

log = logging.getLogger(__name__)
_client = None


def get_redis():
    global _client
    if _client is not None:
        return _client

    from . import config as cfg

    # ── Try real Redis first ────────────────────────────────
    try:
        import redis as _redis
        r = _redis.Redis(
            host=cfg.REDIS_HOST, port=cfg.REDIS_PORT,
            db=cfg.REDIS_DB, decode_responses=True,
            socket_connect_timeout=1,
        )
        r.ping()
        log.info(f"[redis] Connected to real Redis at {cfg.REDIS_HOST}:{cfg.REDIS_PORT}")
        _client = r
        return _client
    except Exception:
        pass

    # ── Fall back to fakeredis ──────────────────────────────
    try:
        import fakeredis
        r = fakeredis.FakeRedis(decode_responses=True)
        log.warning(
            "[redis] Real Redis not available — using fakeredis (in-memory). "
            "Data will NOT persist between restarts."
        )
        _client = r
        return _client
    except ImportError:
        raise RuntimeError(
            "Neither a real Redis server nor fakeredis is available. "
            "Run:  pip install fakeredis"
        )
