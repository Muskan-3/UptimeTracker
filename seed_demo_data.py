"""Generate seven days of clearly labeled SAMPLE data for a demonstration."""

from datetime import datetime, timedelta, timezone
from random import Random

from checker import CheckResult


def sample_checks(urls):
    rng = Random(42)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    for hours_ago in range(167, -1, -1):
        checked_at = end - timedelta(hours=hours_ago)
        for site_index, url in enumerate(urls):
            busy_hour = 130 if 12 <= checked_at.hour <= 17 else 0
            response_ms = 100 + site_index * 25 + busy_hour + rng.randint(0, 90)
            status = rng.choices([200, 503, None], weights=[97, 2, 1])[0]
            error = {200: None, 503: "SAMPLE HTTP 503", None: "SAMPLE timeout"}[status]
            yield url, CheckResult(
                checked_at=checked_at.isoformat(),
                status_code=status,
                response_ms=response_ms if status is not None else None,
                dns_ms=rng.randint(5, 30),
                connect_ms=rng.randint(15, 85),
                is_up=int(status == 200),
                error=error,
            )
