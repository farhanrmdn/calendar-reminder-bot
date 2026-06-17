"""The idempotency guarantee, proven. Uses fakeredis (no real server)."""
import fakeredis
import pytest

from src.dedup import Deduplicator, digest_key


@pytest.fixture
def client():
    return fakeredis.FakeStrictRedis(decode_responses=True)


def test_first_claim_succeeds_second_fails(client):
    deduper = Deduplicator(client, ttl_seconds=3600)
    key = digest_key("chat123", "2026-06-19")

    assert deduper.claim(key) is True    # first run sends
    assert deduper.claim(key) is False   # second run / restart -> no double send
    assert deduper.claim(key) is False   # still blocked


def test_release_allows_retry(client):
    deduper = Deduplicator(client, ttl_seconds=3600)
    key = digest_key("chat123", "2026-06-19")

    assert deduper.claim(key) is True
    deduper.release(key)                  # send failed -> undo the claim
    assert deduper.claim(key) is True     # next run is free to retry


def test_different_days_are_independent(client):
    deduper = Deduplicator(client, ttl_seconds=3600)
    assert deduper.claim(digest_key("chat123", "2026-06-19")) is True
    assert deduper.claim(digest_key("chat123", "2026-06-20")) is True


def test_claim_sets_ttl(client):
    deduper = Deduplicator(client, ttl_seconds=3600)
    key = digest_key("chat123", "2026-06-19")
    deduper.claim(key)
    assert 0 < client.ttl(key) <= 3600    # marker self-expires


def test_digest_key_format():
    assert digest_key("chat123", "2026-06-19") == "digest:chat123:2026-06-19"
    assert digest_key("", "2026-06-19") == "digest:local:2026-06-19"
