
import pytest
import requests

import bale_bot


class FakeResponse:
    def __init__(self, data=None, status_code=200, json_error=None):
        self.data = data
        self.status_code = status_code
        self.json_error = json_error

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def json(self):
        if self.json_error:
            raise self.json_error
        return self.data


def test_get_updates_valid_response(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_get(*args, **kwargs):
        return FakeResponse({
            "ok": True,
            "result": [{"update_id": 1}]
        })

    monkeypatch.setattr(bale_bot.session, "get", fake_get)

    result = bale_bot.get_updates()

    assert result == [{"update_id": 1}]


def test_get_updates_invalid_json(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_get(*args, **kwargs):
        return FakeResponse(json_error=ValueError("Invalid JSON"))

    monkeypatch.setattr(bale_bot.session, "get", fake_get)

    with pytest.raises(ValueError):
        bale_bot.get_updates()


def test_get_updates_http_error(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_get(*args, **kwargs):
        return FakeResponse(status_code=500)

    monkeypatch.setattr(bale_bot.session, "get", fake_get)

    with pytest.raises(requests.HTTPError):
        bale_bot.get_updates()


def test_get_updates_invalid_result(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_get(*args, **kwargs):
        return FakeResponse({
            "ok": True,
            "result": "invalid"
        })

    monkeypatch.setattr(bale_bot.session, "get", fake_get)

    with pytest.raises(RuntimeError):
        bale_bot.get_updates()


def test_send_message_success(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_post(*args, **kwargs):
        return FakeResponse({"ok": True})

    monkeypatch.setattr(bale_bot.session, "post", fake_post)

    assert bale_bot.send_message(123, "سلام") is True


def test_send_message_api_failure(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_post(*args, **kwargs):
        return FakeResponse({"ok": False})

    monkeypatch.setattr(bale_bot.session, "post", fake_post)

    assert bale_bot.send_message(123, "سلام") is False


def test_send_message_network_failure(monkeypatch):
    monkeypatch.setattr(bale_bot, "API_URL", "https://example.test")

    def fake_post(*args, **kwargs):
        raise requests.ConnectionError("Network unavailable")

    monkeypatch.setattr(bale_bot.session, "post", fake_post)

    assert bale_bot.send_message(123, "سلام") is False


def test_split_message():
    result = bale_bot.split_message(
        "A" * 25,
        limit=10
    )

    assert len(result) == 3
    assert "".join(result) == "A" * 25
    assert all(len(part) <= 10 for part in result)

def test_retry_delay_grows_and_has_a_maximum():
    from core.bot_resilience import RetryPolicy

    policy = RetryPolicy(
        initial_delay=2,
        multiplier=2,
        max_delay=10
    )

    assert policy.get_delay(1) == 2
    assert policy.get_delay(2) == 4
    assert policy.get_delay(3) == 8
    assert policy.get_delay(4) == 10
    assert policy.get_delay(5) == 10


def test_failed_update_has_a_retry_limit():
    from core.bot_resilience import UpdateRetryTracker

    tracker = UpdateRetryTracker(max_attempts=3)

    assert tracker.should_retry(41) is True
    assert tracker.should_retry(41) is True
    assert tracker.should_retry(41) is True
    assert tracker.should_retry(41) is False




def test_split_message_invalid_limit():
    with pytest.raises(ValueError):
        bale_bot.split_message("سلام", limit=0)
