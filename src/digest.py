"""Turn a list of events into a human-readable digest message.

Pure function, no I/O -> trivially unit-testable.
"""
from __future__ import annotations

from datetime import date
from typing import List

from .calendar_source import Event


def format_digest(events: List[Event], target: date) -> str:
    header = f"\U0001F4C5 Plans for {target:%A, %d %b %Y}"

    if not events:
        return f"{header}\n\nNothing scheduled — enjoy the free day."

    lines = [header, ""]
    for ev in events:
        if ev.all_day:
            when = "All day"
        else:
            when = f"{ev.start:%H:%M}–{ev.end:%H:%M}"
        line = f"• {when}  {ev.summary}"
        if ev.location:
            line += f"  @ {ev.location}"
        lines.append(line)

    count = len(events)
    lines.append("")
    lines.append(f"{count} event{'s' if count != 1 else ''} tomorrow.")
    return "\n".join(lines)
