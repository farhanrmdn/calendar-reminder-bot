"""Digest formatting is a pure function -> easy, fast tests."""
from datetime import date, datetime

import pytz

from src.calendar_source import Event
from src.digest import format_digest

TZ = pytz.timezone("Asia/Singapore")
DAY = date(2026, 6, 19)


def _ev(summary, h_start, h_end, location="", all_day=False):
    return Event(
        summary=summary,
        start=TZ.localize(datetime(2026, 6, 19, h_start, 0)),
        end=TZ.localize(datetime(2026, 6, 19, h_end, 0)),
        location=location,
        all_day=all_day,
    )


def test_empty_day():
    msg = format_digest([], DAY)
    assert "Nothing scheduled" in msg
    assert "Friday, 19 Jun 2026" in msg


def test_timed_event_shows_window():
    msg = format_digest([_ev("Dentist", 9, 10)], DAY)
    assert "09:00–10:00" in msg
    assert "Dentist" in msg
    assert "1 event tomorrow." in msg


def test_location_is_included():
    msg = format_digest([_ev("Lunch", 12, 13, location="Tiong Bahru")], DAY)
    assert "@ Tiong Bahru" in msg


def test_all_day_event():
    msg = format_digest([_ev("Public Holiday", 0, 0, all_day=True)], DAY)
    assert "All day" in msg


def test_pluralisation_and_ordering_preserved():
    events = [_ev("Standup", 9, 10), _ev("Gym", 18, 19)]
    msg = format_digest(events, DAY)
    assert "2 events tomorrow." in msg
    assert msg.index("Standup") < msg.index("Gym")
