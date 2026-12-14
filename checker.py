"""Measure a website check from the machine running the monitor."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from queue import Empty, Queue
import socket
from threading import Thread
from time import perf_counter
from urllib.parse import urlsplit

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
    deadline = perf_counter() + TIMEOUT
    results = Queue(maxsize=1)

    def check_in_background():
        results.put(run_check(url, checked_at, deadline))

    # A daemon thread also bounds system DNS and HTTP redirects from the caller.
    Thread(target=check_in_background, daemon=True).start()
    try:
        return results.get(timeout=max(0, deadline - perf_counter()))
    except Empty:
        return CheckResult(checked_at, error=f"Check timed out after {TIMEOUT} seconds")


def run_check(url, checked_at, deadline):
    target = urlsplit(url)
    port = target.port or (443 if target.scheme == "https" else 80)
    dns_ms = connect_ms = None

    started = perf_counter()
    try:
        addresses = socket.getaddrinfo(target.hostname, port, type=socket.SOCK_STREAM)
        dns_ms = elapsed_ms(started)
        started = perf_counter()
        for family, kind, protocol, _, address in addresses:
            try:
                with socket.socket(family, kind, protocol) as connection:
                    connection.settimeout(min(1, max(0, deadline - perf_counter())))
                    connection.connect(address)
                connect_ms = elapsed_ms(started)
                break
            except OSError:
                continue
    except OSError:
        pass  # HTTP can still succeed through a proxy.

    remaining = deadline - perf_counter()
    if remaining <= 0:
        return CheckResult(checked_at, dns_ms=dns_ms, connect_ms=connect_ms,
                           error=f"Check timed out after {TIMEOUT} seconds")

    result = check_http(url, checked_at, remaining)
    return replace(result, dns_ms=dns_ms, connect_ms=connect_ms)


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
