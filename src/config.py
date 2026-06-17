"""Configuration loading.

Settings come from two places:
  * config/reminders.json  -> behavioural settings, safe to commit
  * environment variables   -> secrets (tokens), never committed

Keeping secrets out of the JSON is the same separation you'd use in a
real platform: config is code-reviewable, secrets are injected at runtime.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

# Repo root = one level above this file's package.
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = ROOT / "config" / "reminders.json"


@dataclass
class Settings:
    timezone: str
    send_hour: int          # local hour (0-23) the digest is allowed to go out
    sender: str             # which Sender to build: "console" | "telegram"
    dedup_ttl_seconds: int  # how long a "already sent" marker lives in Redis
    redis_url: str
    telegram_token: str
    telegram_chat_id: str

    @property
    def has_telegram(self) -> bool:
        return bool(self.telegram_token and self.telegram_chat_id)


def load_settings(config_path: Path = DEFAULT_CONFIG_PATH) -> Settings:
    """Merge JSON behavioural config with environment secrets."""
    raw = json.loads(Path(config_path).read_text())

    return Settings(
        timezone=raw.get("timezone", "Asia/Singapore"),
        send_hour=int(raw.get("send_hour", 20)),
        sender=os.getenv("SENDER", raw.get("sender", "console")),
        dedup_ttl_seconds=int(raw.get("dedup_ttl_seconds", 129600)),  # 36h default
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        telegram_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
    )
