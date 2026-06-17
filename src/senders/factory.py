"""Factory: pick a Sender by name without the caller knowing the classes.

Adding a new channel (email, Slack, ...) = add a builder to the registry.
No existing code changes — open/closed principle in miniature.
"""
from __future__ import annotations

from typing import Callable, Dict

from ..config import Settings
from .base import Sender
from .console import ConsoleSender
from .telegram import TelegramSender

# name -> builder that takes Settings and returns a Sender
_REGISTRY: Dict[str, Callable[[Settings], Sender]] = {
    "console": lambda s: ConsoleSender(),
    "telegram": lambda s: TelegramSender(s.telegram_token, s.telegram_chat_id),
}


def build_sender(settings: Settings) -> Sender:
    try:
        builder = _REGISTRY[settings.sender]
    except KeyError:
        valid = ", ".join(sorted(_REGISTRY))
        raise ValueError(
            f"Unknown sender '{settings.sender}'. Valid options: {valid}"
        )
    return builder(settings)
