# Calendar Digest Bot

A small, scheduled job that sends you a **digest of tomorrow's calendar events**
once each evening — built to be **idempotent**: it will never send the same
day's digest twice, even if the job restarts, overlaps, or is re-run by hand.

Pulls events from **Google Calendar**, delivers via **Telegram** (or the
console), and uses **Redis** to guarantee exactly-once delivery per day.

## Why this design

| Concern | How it's handled | File |
|---|---|---|
| Exactly-once delivery | Redis `SET NX EX` claim per day | `src/dedup.py` |
| Pluggable channels | Factory pattern (`console` / `telegram`) | `src/senders/` |
| Config vs. secrets | JSON for behaviour, env vars for tokens | `src/config.py`, `.env` |
| Don't fire at 3am | Business-hours guard on `send_hour` | `src/main.py` |
| Failure recovery | Release the dedup claim so the next run retries | `src/main.py` |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# Run the tests (no Redis or Google account needed — uses fakeredis)
pytest -v

# Try it end-to-end against the console (still needs Google creds, see below)
cp .env.example .env        # SENDER=console by default
python -m src.main --force  # --force skips the business-hours guard
```

## Setup for real use

1. **Redis**: `brew install redis && brew services start redis`
2. **Google Calendar API**:
   - In Google Cloud Console: create a project, enable the *Google Calendar API*.
   - Create OAuth credentials (type: *Desktop app*), download as `credentials.json`
     into this folder.
   - First run opens a browser to authorise; a reusable `token.json` is saved.
3. **Telegram** (optional, for phone push):
   - `@BotFather` → `/newbot` → copy the token into `TELEGRAM_BOT_TOKEN`.
   - Message your bot once, then visit
     `https://api.telegram.org/bot<TOKEN>/getUpdates` to read your chat id into
     `TELEGRAM_CHAT_ID`.
   - Set `SENDER=telegram` in `.env`.

## Scheduling

Run it once per evening. The dedup guard makes frequent runs safe, so a simple
cron entry works:

```cron
# every 15 min after 8pm; only the first run each evening actually sends
*/15 20-23 * * *  cd /path/to/calendar-reminder-bot && .venv/bin/python -m src.main
```

## Project layout

```
src/
  config.py           # settings: JSON + env
  calendar_source.py  # Google Calendar -> Event objects
  digest.py           # Event list -> message string (pure)
  dedup.py            # Redis idempotency
  senders/            # Factory + console/telegram channels
  main.py             # orchestration
tests/                # pytest, uses fakeredis (no live services)
```

## Roadmap ideas

- Multi-stage per-event reminders (T-12h / T-1h / T-10m) on top of the digest.
- Add a Slack/email sender (just register it in `senders/factory.py`).
- Detect calendar changes after the digest is sent and issue an update.
```
