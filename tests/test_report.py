from contextlib import closing

from checker import CheckResult
from db import add_site, connect, initialize, insert_check
from report import failures, hourly_statistics, site_statistics, status_counts


def test_uptime_percentage(tmp_path):
    path = tmp_path / "test.db"
    initialize(path)
    with closing(connect(path)) as connection, connection:
        site_id = add_site(connection, "https://example.com")
        insert_check(connection, site_id, CheckResult("2026-01-01T12:00:00+00:00", 200, 100, is_up=1))
        insert_check(connection, site_id, CheckResult("2026-01-02T12:00:00+00:00", 200, 150, is_up=1))
        insert_check(connection, site_id, CheckResult("2026-01-02T12:05:00+00:00", error="Timeout"))
        insert_check(connection, site_id, CheckResult("2026-01-02T12:10:00+00:00", 503, 200, error="HTTP 503"))

        site, = site_statistics(connection)
        assert site["uptime"] == 50.0
        assert site["avg_ms"] == 150.0
        hour, = hourly_statistics(connection)
        assert (hour["hour"], hour["avg_ms"], hour["failures"]) == ("12", 150.0, 2)
        assert [row["error"] for row in failures(connection)] == ["HTTP 503", "Timeout"]
        assert [(row["status_code"], row["check_count"]) for row in status_counts(connection)] == [
            (200, 2), (503, 1), (None, 1),
        ]
