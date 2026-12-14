"""SQLite queries shared by the dashboard views."""

from contextlib import closing

from db import connect
from report import hourly_statistics, site_statistics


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
                "sites": site_statistics(connection), "hours": hourly_statistics(connection)}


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
