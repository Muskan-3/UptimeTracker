"""Generate a Markdown report and charts from monitored checks."""


def site_statistics(connection):
    return connection.execute(
        """
        SELECT s.url, AVG(c.response_ms) AS avg_ms, COUNT(*) AS check_count,
               100.0 * AVG(c.is_up) AS uptime
        FROM sites AS s
        JOIN checks AS c ON c.site_id = s.id
        GROUP BY s.id
        ORDER BY s.url
        """
    ).fetchall()


def failures(connection):
    return connection.execute(
        """
        SELECT s.url, c.checked_at, c.status_code, c.error
        FROM checks AS c
        JOIN sites AS s ON s.id = c.site_id
        WHERE c.is_up = 0
        ORDER BY c.checked_at DESC, c.id DESC
        """
    ).fetchall()
