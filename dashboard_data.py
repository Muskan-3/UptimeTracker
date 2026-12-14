"""SQLite queries shared by the dashboard views."""

from contextlib import closing

from db import add_site, connect, initialize, insert_check, record_round
from report import failures, hourly_statistics, site_statistics, status_counts


def table_exists(connection, name):
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,),
    ).fetchone() is not None


def read_dashboard(path):
    if not path.is_file():
        return None

    with closing(connect(path)) as connection:
        connection.execute("BEGIN")
        if not table_exists(connection, "checks"):
            return None
        metrics = dashboard_metrics(connection)
        if not metrics["total_checks"]:
            return None
        latest, has_round = latest_results(connection)
        return {"metrics": metrics, "latest": latest, "has_round": has_round,
                "sites": site_statistics(connection), "hours": hourly_statistics(connection),
                "statuses": status_counts(connection), "failures": failures(connection, limit=20)}


def dashboard_metrics(connection):
    return dict(connection.execute(
        """
        SELECT COUNT(*) AS total_checks, 100.0 * AVG(is_up) AS uptime,
               AVG(response_ms) AS avg_ms, COALESCE(SUM(1 - is_up), 0) AS failed_checks
        FROM checks
        """
    ).fetchone())

def latest_results(connection):
    columns = """
        SELECT s.url, c.status_code, c.response_ms, c.dns_ms, c.connect_ms, c.is_up
        FROM sites AS s JOIN checks AS c ON c.site_id = s.id
    """
    if table_exists(connection, "check_rounds"):
        completed = connection.execute(columns + """
            JOIN check_rounds AS r ON r.check_id = c.id
            WHERE r.round_id = (SELECT MAX(round_id) FROM check_rounds)
            ORDER BY c.id
        """).fetchall()
        if completed:
            return completed, True

    # Databases created before round tracking still have a latest result per site.
    latest = connection.execute(columns + """
        WHERE c.id = (SELECT MAX(previous.id) FROM checks AS previous WHERE previous.site_id = s.id)
        ORDER BY s.url
    """).fetchall()
    return latest, False

def site_history(path, url):
    with closing(connect(path)) as connection:
        return connection.execute(
            """
            SELECT c.checked_at, c.response_ms
            FROM checks AS c JOIN sites AS s ON s.id = c.site_id
            WHERE s.url = ?
            ORDER BY c.checked_at DESC, c.id DESC LIMIT 500
            """,
            (url,),
        ).fetchall()[::-1]

def save_round(path, results):
    """Persist the completed batch in one short transaction."""
    initialize(path)
    with closing(connect(path)) as connection, connection:
        check_ids = []
        for url, result in results:
            site_id = add_site(connection, url)
            check_ids.append(insert_check(connection, site_id, result))
        record_round(connection, check_ids)


def site_overview(connection):
    """Latest result per site, including sites with no checks yet."""
    return connection.execute(
        """
        SELECT s.id, s.url, c.status_code, c.response_ms, c.dns_ms, c.connect_ms,
               c.is_up, c.checked_at,
               (SELECT 100.0 * AVG(is_up) FROM checks
                WHERE site_id = s.id AND checked_at >= datetime('now', '-24 hours')) AS uptime_24h
        FROM sites AS s
        LEFT JOIN checks AS c ON c.id = (
            SELECT id FROM checks WHERE site_id = s.id ORDER BY checked_at DESC, id DESC LIMIT 1
        )
        ORDER BY s.url
        """
    ).fetchall()


def sites_up_down(connection):
    """Count sites currently up or down from their latest result."""
    row = connection.execute(
        """
        SELECT COALESCE(SUM(c.is_up), 0) AS up_now,
               COALESCE(SUM(1 - c.is_up), 0) AS down_now,
               MAX(c.checked_at) AS last_checked_at
        FROM sites AS s
        LEFT JOIN checks AS c ON c.id = (
            SELECT id FROM checks WHERE site_id = s.id ORDER BY checked_at DESC, id DESC LIMIT 1
        )
        """
    ).fetchone()
    return dict(row)


def site_series(connection, site_id, hours=None, limit=None):
    """A site's check history, oldest first, by a recent window or a row limit."""
    if limit:
        rows = connection.execute(
            """
            SELECT checked_at, response_ms, is_up, status_code FROM checks
            WHERE site_id = ? ORDER BY checked_at DESC, id DESC LIMIT ?
            """,
            (site_id, limit),
        ).fetchall()
        return rows[::-1]
    return connection.execute(
        """
        SELECT checked_at, response_ms, is_up, status_code FROM checks
        WHERE site_id = ? AND checked_at >= datetime('now', ?)
        ORDER BY checked_at, id
        """,
        (site_id, f"-{hours or 24} hours"),
    ).fetchall()
