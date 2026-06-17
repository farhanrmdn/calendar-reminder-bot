"""Prints to stdout. Zero-config channel for local dev and tests."""
from __future__ import annotations

from .base import Sender


class ConsoleSender(Sender):
    def send(self, message: str) -> None:
        print("\n----- REMINDER -----")
        print(message)
        print("--------------------\n")
