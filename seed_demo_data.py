"""Generate seven days of clearly labeled SAMPLE data for a demonstration."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from itertools import groupby
from random import Random

from checker import CheckResult
from db import DEMO_DB_PATH, add_site, connect, initialize, insert_check, record_round
from monitor import load_sites


def sample_checks(urls):
    rng = Random(42)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    for hours_ago in range(167, -1, -1):
        checked_at = end - timedelta(hours=hours_ago)
        for site_index, url in enumerate(urls):
            busy_hour = 130 if 12 <= checked_at.hour <= 17 else 0
            response_ms = 100 + site_index * 25 + busy_hour + rng.randint(0, 90)
            status = rng.choices([200, 503, None], weights=[97, 2, 1])[0]
            error = {200: None, 503: "SAMPLE HTTP 503", None: "SAMPLE timeout"}[status]
            yield url, CheckResult(
                checked_at=checked_at.isoformat(),
                status_code=status,
                response_ms=response_ms if status is not None else None,
                dns_ms=rng.randint(5, 30),
                connect_ms=rng.randint(15, 85),
                is_up=int(status == 200),
                error=error,
            )


def seed_database(path, urls, *, overwrite=False):
    """Fill an empty sample database, or replace it when explicitly requested."""
    initialize(path)
    with closing(connect(path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if overwrite:
            connection.execute("DELETE FROM checks")
            connection.execute("DELETE FROM sites")
        elif connection.execute("SELECT 1 FROM checks LIMIT 1").fetchone():
            return connection.execute("SELECT COUNT(*) FROM checks").fetchone()[0]

        site_ids = {url: add_site(connection, url) for url in urls}
        for _, round_results in groupby(sample_checks(urls), key=lambda item: item[1].checked_at):
            check_ids = [
                insert_check(connection, site_ids[url], result) for url, result in round_results
            ]
            record_round(connection, check_ids)
        return connection.execute("SELECT COUNT(*) FROM checks").fetchone()[0]


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", required=True, help="Replace SAMPLE rows in demo.db.")
    parser.parse_args()

    # Do not follow a link to another database when regenerating the sample.
    if DEMO_DB_PATH.is_symlink() or (DEMO_DB_PATH.exists() and DEMO_DB_PATH.stat().st_nlink > 1):
        parser.error("demo.db must be a standalone file.")

    count = seed_database(DEMO_DB_PATH, load_sites(), overwrite=True)
    print(f"Saved {count} SAMPLE checks to {DEMO_DB_PATH.name}.")


if __name__ == "__main__":
    main()
