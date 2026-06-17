"""Factory wiring + business-hours guard."""
import pytest

from src.config import Settings
from src.main import within_business_hours
from src.senders.console import ConsoleSender
from src.senders.factory import build_sender
from src.senders.telegram import TelegramSender


def _settings(**overrides):
    base = dict(
        timezone="Asia/Singapore",
        send_hour=20,
        sender="console",
        dedup_ttl_seconds=3600,
        redis_url="redis://localhost:6379/0",
        telegram_token="",
        telegram_chat_id="",
    )
    base.update(overrides)
    return Settings(**base)


def test_factory_builds_console():
    assert isinstance(build_sender(_settings(sender="console")), ConsoleSender)


def test_factory_builds_telegram():
    s = _settings(sender="telegram", telegram_token="t", telegram_chat_id="c")
    assert isinstance(build_sender(s), TelegramSender)


def test_factory_rejects_unknown():
    with pytest.raises(ValueError, match="Unknown sender"):
        build_sender(_settings(sender="carrier-pigeon"))


def test_telegram_requires_credentials():
    with pytest.raises(ValueError):
        build_sender(_settings(sender="telegram"))  # no token/chat id


from datetime import datetime
import pytz

TZ = pytz.timezone("Asia/Singapore")


def test_business_hours_guard():
    s = _settings(send_hour=20)
    before = TZ.localize(datetime(2026, 6, 18, 19, 59))
    after = TZ.localize(datetime(2026, 6, 18, 20, 0))
    assert within_business_hours(s, before) is False
    assert within_business_hours(s, after) is True
