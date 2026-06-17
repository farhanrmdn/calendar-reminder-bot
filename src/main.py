"""Orchestrator: the nightly digest job.

Flow:
  1. business-hours guard  -> bail if it's not digest time yet
  2. claim today's dedup key (Redis SETNX)  -> bail if already sent
  3. fetch tomorrow's events
  4. format + send
  5. on send failure, release the claim so the next run retries

Run it as a one-shot from cron / GitHub Actions schedule:
    python -m src.main
Add --force to bypass the business-hours guard (handy for manual testing).
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime

import pytz
import redis

from . import calendar_source, dedup
from .config import Settings, load_settings
from .digest import format_digest
from .senders.factory import build_sender


def within_business_hours(settings: Settings, now: datetime) -> bool:
    """Only allow the digest at or after the configured send_hour."""
    return now.hour >= settings.send_hour


def run(force: bool = False) -> int:
    settings = load_settings()
    tz = pytz.timezone(settings.timezone)
    now = datetime.now(tz)

    if not force and not within_business_hours(settings, now):
        print(
            f"Skipping: {now:%H:%M} is before send_hour={settings.send_hour:02d}:00."
        )
        return 0

    target = calendar_source.tomorrow(settings.timezone)
    key = dedup.digest_key(settings.telegram_chat_id, target.isoformat())

    client = redis.from_url(settings.redis_url, decode_responses=True)
    deduper = dedup.Deduplicator(client, settings.dedup_ttl_seconds)

    if not deduper.claim(key):
        print(f"Already sent digest for {target} (key={key}). Nothing to do.")
        return 0

    try:
        events = calendar_source.fetch_events(target, settings.timezone)
        message = format_digest(events, target)
        build_sender(settings).send(message)
        print(f"Sent digest for {target}: {len(events)} event(s).")
        return 0
    except Exception as exc:  # noqa: BLE001 - top-level job boundary
        deduper.release(key)  # let the next run try again
        print(f"Failed to send digest, released claim. Error: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Send tomorrow's calendar digest.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignore the business-hours guard (for manual testing).",
    )
    args = parser.parse_args()
    return run(force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
