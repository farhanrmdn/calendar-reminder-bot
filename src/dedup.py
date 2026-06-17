"""Redis-backed idempotency.

This is the heart of the project. The job may run more than once for the
same day (cron overlap, a manual re-run, a crashed-and-restarted container).
We must send the digest *exactly once* per day.

The trick is an atomic Redis SET with NX (set-if-not-exists) + EX (expiry):

    SET key 1 NX EX <ttl>

`claim()` returns True only for the *first* caller. Everyone after that gets
False and quietly exits. The TTL means the marker self-cleans, so the keyspace
never grows unbounded.
"""
from __future__ import annotations


class Deduplicator:
    def __init__(self, client, ttl_seconds: int) -> None:
        self._client = client
        self._ttl = ttl_seconds

    def claim(self, key: str) -> bool:
        """Atomically claim `key`. True = you're first, go ahead and send."""
        return bool(self._client.set(key, "1", nx=True, ex=self._ttl))

    def release(self, key: str) -> None:
        """Undo a claim. Call this if sending failed, so the next run retries."""
        self._client.delete(key)


def digest_key(chat_id: str, date_iso: str) -> str:
    """Stable, human-readable dedup key: digest:<chat>:<YYYY-MM-DD>."""
    return f"digest:{chat_id or 'local'}:{date_iso}"
