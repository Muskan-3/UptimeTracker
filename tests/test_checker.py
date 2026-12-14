from contextlib import nullcontext
from types import SimpleNamespace

import pytest
import requests

from checker import check_http

CHECKED_AT = "2026-01-01T12:00:00+00:00"


@pytest.mark.parametrize(("status", "is_up"), [(200, 1), (404, 0)])
def test_http_status(monkeypatch, status, is_up):
    def fake_get(url, timeout):
        assert url == "https://example.com"
        assert timeout == 10
        return nullcontext(SimpleNamespace(status_code=status))

    monkeypatch.setattr(requests, "get", fake_get)
    result = check_http("https://example.com", CHECKED_AT, 10)
    assert result.status_code == status
    assert result.is_up == is_up
    assert result.response_ms >= 0


@pytest.mark.parametrize("exception", [requests.exceptions.Timeout, requests.exceptions.ConnectionError])
def test_request_failure(monkeypatch, exception):
    def fake_get(url, timeout):
        raise exception("Network unavailable")

    monkeypatch.setattr(requests, "get", fake_get)
    result = check_http("https://example.com", CHECKED_AT, 10)
    assert result.status_code is None
    assert result.is_up == 0
    assert result.error == f"{exception.__name__}: Network unavailable"
