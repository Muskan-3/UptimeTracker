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
