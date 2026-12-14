# Website Uptime and Performance Monitor

This Python microproject checks public websites, records uptime and timing measurements in SQLite, and produces a Markdown report and two charts.


## Architecture

```text
sites.txt -> monitor.py -> checker.py -> Public websites
                  |                      DNS, TCP and HTTP
                  v
       SQLite uptime.db (sites + checks)
                  |
                  v
            report.py -> Markdown report + PNG charts
```

| Subject | How the project uses it |
| --- | --- |
| Networks | Resolve the hostname, open a TCP connection and time the HTTP request. |
| DBMS | Store sites and checks in related tables, enforce the foreign key, index site and timestamp, and aggregate measurements with SQL. |
| Cloud | Run the monitor in Docker and have GitHub Actions run tests and a one-round smoke check after each push. |

The checker times a direct DNS lookup and TCP probe for the configured host. It then measures the complete HTTP request separately, including redirects and body download. Requests may resolve or connect again, so the three timings should be read individually. If a phase produces no measurement, SQLite stores NULL. A check is DOWN if it times out, encounters a request error, or receives a final HTTP status of 400 or higher. The ten-second limit applies to the full check.

Uptime is the percentage of stored checks that succeeded. Response averages use completed HTTP requests, including HTTP error responses. Schedule gaps contribute no checks. The busiest hour is the UTC hour with the most checks in the database.


## Setup

Use Python 3.10 or newer and run the commands from this project folder.

```bash
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on Linux or macOS. In Windows PowerShell, use `.\.venv\Scripts\Activate.ps1`. You can also invoke the environment's Python executable directly.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Monitor and report

```bash
python monitor.py --once
python monitor.py --interval 300
python report.py
```

The first command checks the 15 URLs in `sites.txt` once. The second starts a round every five minutes and runs until you press Ctrl+C. Use the report command after a round has finished or from a second terminal while monitoring continues. Each check is saved immediately in `uptime.db`.

Open `reports/report.md` for uptime, averages, the top five slowest sites, UTC hour patterns, status counts, and failures. The charts are saved alongside it as `response_by_site.png` and `response_by_hour.png`.

Example terminal output:

```text
2026-12-14T06:30:00+00:00  UP    https://python.org  HTTP 200 | 187.42 ms
2026-12-14T06:30:01+00:00  DOWN  https://irctc.co.in  HTTP 403 | 322.11 ms
```
