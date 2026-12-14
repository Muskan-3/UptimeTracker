"""Record two intentional failure probes for a presentation."""

import argparse
from dataclasses import replace

from checker import check_site
from dashboard_data import save_round
from db import DB_PATH, DEMO_DB_PATH

DEMO_URLS = ("https://httpstat.us/503", "https://uptime-demo.invalid")


def simulate_failure(path=DEMO_DB_PATH):
    """Record the two demonstration probes and return what was saved."""
    results = []
    for url in DEMO_URLS:
        result = check_site(url)
        if result.error:
            result = replace(result, error=f"DEMO · {result.error}")
        results.append((url, result))
    save_round(path, results)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo-failure", action="store_true", required=True)
    parser.add_argument("--database", choices=["live", "sample"], default="sample")
    args = parser.parse_args()
    path = DB_PATH if args.database == "live" else DEMO_DB_PATH

    results = simulate_failure(path)
    for url, result in results:
        state = "UP" if result.is_up else "DOWN"
        status = f"HTTP {result.status_code}" if result.status_code is not None else "No HTTP response"
        print(f"{state}  {url}  {status}")
    print(f"Saved {len(results)} demo probes to {path.name}.")


if __name__ == "__main__":
    main()
