"""Check the configured websites and save results to SQLite."""

import argparse
from contextlib import closing
from time import monotonic, sleep
from urllib.parse import urlsplit

from checker import check_site
from db import PROJECT_DIR, add_site, connect, initialize, insert_check, record_round

SITES_PATH = PROJECT_DIR / "sites.txt"


def load_sites(path=SITES_PATH):
    urls = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        url = line.strip()
        if not url or url.startswith("#"):
            continue
        try:
            target = urlsplit(url)
            port = target.port
            if target.scheme not in {"http", "https"} or not target.hostname or port == 0:
                raise ValueError
        except ValueError:
            raise ValueError(f"{path.name}, line {line_number}: expected an HTTP(S) URL") from None
        urls.append(url)
    if not urls:
        raise ValueError(f"{path.name} has no website URLs.")
    return urls


def run_round(connection, urls):
    check_ids = []
    for url in urls:
        result = check_site(url)
        with connection:
            site_id = add_site(connection, url)
            check_ids.append(insert_check(connection, site_id, result))

        state = "UP" if result.is_up else "DOWN"
        details = []
        if result.status_code is not None:
            details.append(f"HTTP {result.status_code}")
        if result.response_ms is not None:
            details.append(f"{result.response_ms:.2f} ms")
        if result.error and result.status_code is None:
            details.append(result.error)
        print(f"{result.checked_at}  {state:4}  {url}  {' | '.join(details)}", flush=True)
    with connection:
        record_round(connection, check_ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Run one round and exit.")
    parser.add_argument("--interval", type=int, default=300, help="Seconds between rounds (default: 300).")
    args = parser.parse_args()
    if args.interval < 1:
        parser.error("--interval must be at least 1 second.")

    try:
        urls = load_sites()
    except (OSError, ValueError) as error:
        parser.error(str(error))

    try:
        initialize()
        with closing(connect()) as connection:
            while True:
                started = monotonic()
                run_round(connection, urls)
                if args.once:
                    break
                sleep(max(0, args.interval - (monotonic() - started)))
    except KeyboardInterrupt:
        print("\nMonitor stopped.", flush=True)


if __name__ == "__main__":
    main()
