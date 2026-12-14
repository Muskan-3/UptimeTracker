"""SQLite queries shared by the dashboard views."""

from contextlib import closing

from db import connect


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
        return {"metrics": metrics}


def dashboard_metrics(connection):
    return dict(connection.execute(
        """
        SELECT COUNT(*) AS total_checks, 100.0 * AVG(is_up) AS uptime,
               AVG(response_ms) AS avg_ms, COALESCE(SUM(1 - is_up), 0) AS failed_checks
        FROM checks
        """
    ).fetchone())
