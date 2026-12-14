from contextlib import closing

from checker import CheckResult
from db import add_site, connect, initialize


def test_create_database(tmp_path):
    path = tmp_path / "test.db"
    initialize(path)
    initialize(path)
    with closing(connect(path)) as connection:
        tables = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        assert {row["name"] for row in tables} == {"sites", "checks", "check_rounds"}
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        columns = connection.execute("PRAGMA index_info('idx_checks_site_time')")
        assert [row["name"] for row in columns] == ["site_id", "checked_at"]


def test_insert_check(tmp_path):
    from db import insert_check

    path = tmp_path / "test.db"
    initialize(path)
    with closing(connect(path)) as connection, connection:
        url = "https://example.com"
        site_id = add_site(connection, url)
        assert add_site(connection, url) == site_id
        result = CheckResult(
            checked_at="2026-01-01T12:00:00+00:00", status_code=200,
            response_ms=125.0, dns_ms=7.0, connect_ms=23.0, is_up=1,
        )
        insert_check(connection, site_id, result)

    with closing(connect(path)) as connection:
        row = connection.execute("SELECT * FROM checks").fetchone()
        assert row["site_id"] == site_id
        assert all(row[name] == value for name, value in vars(result).items())
