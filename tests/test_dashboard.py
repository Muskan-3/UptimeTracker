from contextlib import closing
from checker import CheckResult
from dashboard_data import dashboard_metrics, read_dashboard, save_round
from db import add_site, connect, initialize, insert_check

SITE = "https://example.com"
OTHER_SITE = "https://python.org"
FIRST = CheckResult("2026-01-01T12:00:00+00:00", 200, 100, is_up=1)
FAILED = CheckResult("2026-01-01T12:05:00+00:00", error="Timeout")


def test_dashboard_metrics(tmp_path):
    path = tmp_path / "metrics.db"
    save_round(path, [(SITE, FIRST), (OTHER_SITE, FAILED)])

    with closing(connect(path)) as connection:
        assert dashboard_metrics(connection) == {
            "total_checks": 2, "uptime": 50.0, "avg_ms": 100.0, "failed_checks": 1,
        }


def test_read_dashboard_handles_missing_and_empty_databases(tmp_path):
    path = tmp_path / "empty.db"
    assert read_dashboard(path) is None
    assert not path.exists()

    path.touch()
    assert read_dashboard(path) is None
    initialize(path)
    assert read_dashboard(path) is None


def test_latest_completed_round_ignores_partial_writes(tmp_path):
    path = tmp_path / "rounds.db"
    save_round(path, [(SITE, FIRST), (OTHER_SITE, FIRST)])
    with closing(connect(path)) as monitor, monitor:
        site_id = add_site(monitor, SITE)
        insert_check(monitor, site_id, FAILED)

    dashboard = read_dashboard(path)
    assert dashboard["has_round"]
    assert dashboard["metrics"]["total_checks"] == 3
    assert [(row["url"], row["is_up"]) for row in dashboard["latest"]] == [
        (SITE, 1), (OTHER_SITE, 1),
    ]
