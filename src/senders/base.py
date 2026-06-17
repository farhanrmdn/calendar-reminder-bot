"""Sender interface. Every delivery channel implements `send`."""
from __future__ import annotations

import abc


class Sender(abc.ABC):
    @abc.abstractmethod
    def send(self, message: str) -> None:
        """Deliver `message`. Raise on failure so the caller can react."""
        raise NotImplementedError
