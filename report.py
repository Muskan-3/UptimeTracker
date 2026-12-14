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


def hourly_statistics(connection):
    return connection.execute(
        """
        SELECT strftime('%H', checked_at) AS hour,
               AVG(response_ms) AS avg_ms, SUM(1 - is_up) AS failures,
               COUNT(*) AS check_count
        FROM checks
        GROUP BY strftime('%H', checked_at)
        ORDER BY hour
        """
    ).fetchall()


def status_counts(connection):
    return connection.execute(
        """
        SELECT status_code, COUNT(*) AS check_count
        FROM checks
        GROUP BY status_code
        ORDER BY status_code IS NULL, status_code
        """
    ).fetchall()


def slowest_sites(sites):
    measured = [site for site in sites if site["avg_ms"] is not None]
    return sorted(measured, key=lambda site: site["avg_ms"], reverse=True)[:5]


def findings(slowest, hours, failed):
    if not hours:
        return ["No checks recorded."]

    lines = []
    if slowest:
        site = slowest[0]
        lines.append(f"Slowest site was {site['url']} at {site['avg_ms']:.2f} ms on average.")
    busiest = max(hours, key=lambda row: row["check_count"])
    lines.append(f"Busiest hour was {busiest['hour']}:00 UTC with {busiest['check_count']} checks.")
    measured = [hour for hour in hours if hour["avg_ms"] is not None]
    if measured:
        slow_hour = max(measured, key=lambda row: row["avg_ms"])
        lines.append(f"Slowest hour was {slow_hour['hour']}:00 UTC at {slow_hour['avg_ms']:.2f} ms on average.")
    if failed:
        affected = len({row["url"] for row in failed})
        lines.append(f"{len(failed)} failed checks across {affected} sites.")
    else:
        lines.append("No downtime recorded.")
    return lines
