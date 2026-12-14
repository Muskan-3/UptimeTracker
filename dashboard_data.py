"""SQLite queries shared by the dashboard views."""

def dashboard_metrics(connection):
    return dict(connection.execute(
        """
        SELECT COUNT(*) AS total_checks, 100.0 * AVG(is_up) AS uptime,
               AVG(response_ms) AS avg_ms, COALESCE(SUM(1 - is_up), 0) AS failed_checks
        FROM checks
        """
    ).fetchone())
