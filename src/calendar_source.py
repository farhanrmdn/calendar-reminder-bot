"""Fetch tomorrow's events from Google Calendar.

OAuth flow (one-time):
  1. Create OAuth 2.0 "Desktop app" credentials in Google Cloud Console.
  2. Enable the Google Calendar API for that project.
  3. Download the client secret JSON to ./credentials.json
  4. First run opens a browser to authorise; a reusable token is saved to
     ./token.json so later runs are non-interactive (good for cron/CI).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import List

import pytz

# Read-only scope: this bot never modifies your calendar.
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = ROOT / "credentials.json"
TOKEN_PATH = ROOT / "token.json"


@dataclass
class Event:
    summary: str
    start: datetime
    end: datetime
    location: str
    all_day: bool


def _load_credentials():
    """Lazy import so tests don't need the Google libraries installed."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())

    return creds


def _day_bounds(target: date, tz: pytz.BaseTzInfo):
    """Return tz-aware (start, end) datetimes spanning the whole target day."""
    start = tz.localize(datetime.combine(target, time.min))
    end = tz.localize(datetime.combine(target, time.max))
    return start, end


def fetch_events(target: date, timezone: str) -> List[Event]:
    """Return all events on `target` (the user's local day), sorted by start."""
    from googleapiclient.discovery import build

    tz = pytz.timezone(timezone)
    time_min, time_max = _day_bounds(target, tz)

    service = build("calendar", "v3", credentials=_load_credentials())
    resp = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=time_min.isoformat(),
            timeMax=time_max.isoformat(),
            singleEvents=True,       # expand recurring events into instances
            orderBy="startTime",
        )
        .execute()
    )
    return [_parse(item, tz) for item in resp.get("items", [])]


def _parse(item: dict, tz: pytz.BaseTzInfo) -> Event:
    start_raw = item["start"]
    end_raw = item["end"]
    all_day = "date" in start_raw  # all-day events use "date", timed use "dateTime"

    if all_day:
        start = tz.localize(datetime.fromisoformat(start_raw["date"]))
        end = tz.localize(datetime.fromisoformat(end_raw["date"]))
    else:
        start = datetime.fromisoformat(start_raw["dateTime"]).astimezone(tz)
        end = datetime.fromisoformat(end_raw["dateTime"]).astimezone(tz)

    return Event(
        summary=item.get("summary", "(no title)"),
        start=start,
        end=end,
        location=item.get("location", ""),
        all_day=all_day,
    )


def tomorrow(timezone: str) -> date:
    tz = pytz.timezone(timezone)
    return (datetime.now(tz) + timedelta(days=1)).date()
