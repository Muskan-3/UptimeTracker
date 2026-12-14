"""Measure a website check from the machine running the monitor."""

from dataclasses import dataclass
from datetime import datetime, timezone
from time import perf_counter

import requests

TIMEOUT = 10


@dataclass(frozen=True)
class CheckResult:
    checked_at: str
    status_code: int | None = None
    response_ms: float | None = None
    dns_ms: float | None = None
    connect_ms: float | None = None
    is_up: int = 0
    error: str | None = None


def elapsed_ms(started):
    return round((perf_counter() - started) * 1000, 2)


def check_site(url):
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return check_http(url, checked_at, TIMEOUT)


def check_http(url, checked_at, timeout):
    started = perf_counter()
    try:
        with requests.get(url, timeout=timeout) as response:
            status = response.status_code
            return CheckResult(
                checked_at=checked_at,
                status_code=status,
                response_ms=elapsed_ms(started),
                is_up=int(status < 400),
                error=f"HTTP {status}" if status >= 400 else None,
            )
    except requests.exceptions.RequestException as error:
        return CheckResult(checked_at=checked_at, error=f"{type(error).__name__}: {error}")
