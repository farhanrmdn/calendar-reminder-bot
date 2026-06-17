"""Telegram delivery via the Bot API.

Setup:
  1. Message @BotFather, /newbot, copy the token  -> TELEGRAM_BOT_TOKEN
  2. Start a chat with your new bot (send it any message).
  3. Get your chat id: open
     https://api.telegram.org/bot<TOKEN>/getUpdates  and read result[].message.chat.id
     -> TELEGRAM_CHAT_ID
"""
from __future__ import annotations

import requests

from .base import Sender

API = "https://api.telegram.org/bot{token}/sendMessage"
TIMEOUT_SECONDS = 10


class TelegramSender(Sender):
    def __init__(self, token: str, chat_id: str) -> None:
        if not token or not chat_id:
            raise ValueError(
                "Telegram sender needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID"
            )
        self._token = token
        self._chat_id = chat_id

    def send(self, message: str) -> None:
        resp = requests.post(
            API.format(token=self._token),
            json={"chat_id": self._chat_id, "text": message},
            timeout=TIMEOUT_SECONDS,
        )
        resp.raise_for_status()  # non-2xx -> exception -> caller releases dedup claim
