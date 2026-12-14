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


def display_ms(value):
    return "-" if value is None else f"{value:.2f}"


def display_status(status):
    return "No HTTP response" if status is None else str(status)


def table(headers, rows):
    def row_text(row):
        cells = [str(cell).replace("|", "\\|").replace("\r", " ").replace("\n", " ") for cell in row]
        return "| " + " | ".join(cells) + " |"

    return "\n".join([row_text(headers), row_text(["---"] * len(headers)),
                      *(row_text(row) for row in rows)])


def markdown_report(sites, hours, failed, statuses, *, demo=False):
    slowest = slowest_sites(sites)
    title = "# Website Uptime Report (SAMPLE DATA)" if demo else "# Website Uptime Report"
    sections = [
        title,
        "All timestamps and hour groups are in UTC. Response averages use completed HTTP requests.",
        "## Findings",
        "\n".join(f"- {line}" for line in findings(slowest, hours, failed)),
        "## Site performance",
        table(("Site", "Average response (ms)", "Uptime (%)", "Checks"),
              ((row["url"], display_ms(row["avg_ms"]), f"{row['uptime']:.2f}", row["check_count"])
               for row in sites)),
        "## Top 5 slowest sites",
        table(("Site", "Average response (ms)"),
              ((row["url"], display_ms(row["avg_ms"])) for row in slowest))
        if slowest else "No completed HTTP requests.",
        "## Time of day (UTC)",
        table(("Hour", "Average response (ms)", "Failures", "Checks"),
              ((row["hour"] + ":00", display_ms(row["avg_ms"]), row["failures"], row["check_count"])
               for row in hours)),
        "## Status code distribution",
        table(("Status", "Checks"),
              ((display_status(row["status_code"]), row["check_count"]) for row in statuses)),
        "## Failures",
        table(("Site", "Time (UTC)", "Status", "Error"),
              ((row["url"], row["checked_at"], display_status(row["status_code"]), row["error"] or "-")
               for row in failed))
        if failed else "No failed checks.",
    ]
    return "\n\n".join(sections) + "\n"
