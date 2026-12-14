# Website Uptime and Performance Monitor

This Python microproject checks public websites, records uptime and timing measurements in SQLite, and turns that data into a Markdown report, two charts, and a live FastAPI website with a presentable dashboard.

[Open the website](http://localhost:8000) on the computer running it. See [Website and live demo](#website-and-live-demo) for startup commands.

## Architecture

```text
sites.txt -> monitor.py -> checker.py -> Public websites
                  |                      DNS, TCP and HTTP
                  v
       SQLite uptime.db (sites + checks)
                  |
        +---------+----------+
        v                    v
  report.py              server.py (FastAPI)
  Markdown + PNG charts   web/ (HTML, CSS, vanilla JS dashboard)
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


## Sample data

```bash
python seed_demo_data.py --demo
python report.py --demo
```

The seed command replaces the synthetic rows in `demo.db` with 168 hourly rounds, for seven days of SAMPLE data. The demo report and charts are labeled and written under `demo_reports/`.

## Docker

The image's default command serves the website with uvicorn.

```bash
docker build -t uptime-monitor .
docker run --rm -p 8000:8000 --mount type=volume,source=uptime-data,target=/data uptime-monitor
```

Open [http://localhost:8000](http://localhost:8000). `uptime.db` is stored in the named volume, so it survives container restarts. To run the CLI monitor instead, override the entrypoint:

```bash
docker run --rm --mount type=volume,source=uptime-data,target=/data --entrypoint python uptime-monitor -u monitor.py --once
docker run --rm -it --mount type=volume,source=uptime-data,target=/data --entrypoint python uptime-monitor -u monitor.py --interval 300
```

To generate the report or inspect the database on the host, use a bind mount in place of the named volume. In PowerShell, this mounts the project directory so the database is available to the local report command.

```powershell
docker run --rm --mount "type=bind,source=$PWD,target=/data" --entrypoint python uptime-monitor -u monitor.py --once
python report.py
```


## Run it for a week

Use one scheduler to run `--once` every five minutes. Keep the machine on and connected during the collection period.

### Linux or macOS with cron

Run `crontab -e` and add this entry after replacing `/path/to/Uptime_monitoring` with your project path.

```cron
*/5 * * * * cd "/path/to/Uptime_monitoring" && ./.venv/bin/python monitor.py --once >> monitor.log 2>&1
```

Remove the entry after seven days and run `python report.py` from the project folder.

### Windows Task Scheduler

1. Select **Create Task** and give it a name such as **Website Uptime Monitor**.
2. Add a trigger for your chosen start time. Set it to repeat every **5 minutes** for **7 days**. If your Windows version lacks the seven-day option, use an indefinite repeat and disable the task after a week.
3. Choose **Start a program**. Set **Program/script** to the full path to `.venv\Scripts\python.exe`, **Add arguments** to `monitor.py --once`, and **Start in** to the full path to the project folder.
4. Use **Do not start a new instance** if the task is already running. Run the task once from Task Scheduler and check that `uptime.db` appears.
5. After seven days, open PowerShell in the project folder and run `python report.py` from the virtual environment.


## Website and live demo

Install the requirements, prepare the sample data, and start the website from this project folder.

```bash
python -m pip install -r requirements.txt
python seed_demo_data.py --demo
python -m uvicorn server:app --reload
```

Open [http://localhost:8000](http://localhost:8000). The FastAPI backend (`server.py`) reuses `checker.py` and `db.py`, and uses SQLite's WAL mode with short-lived connections, so the website and the CLI monitor can run at the same time without "database is locked" errors.

### Features

- A live dashboard: metric cards, a per-site status grid with UP/DOWN badges and sparklines, and charts for response per site, response by hour, status codes, and one site's history.
- **Run check now** checks every site in `sites.txt` and streams each result to the page as it completes (Server-Sent Events) with a live progress bar.
- A **Live data / Sample data** switch. Sample data shows a clear SAMPLE DATA badge everywhere, and a **Simulate outage** button records a real DOWN result without touching `sites.txt` or the live database.
- Add or remove monitored sites from the browser. URLs are checked for an `http(s)` scheme and resolved to reject private, loopback and link-local addresses before being added, and the list is capped at 30 sites.
- Auto-written findings, a CSV export of every check, dark and light themes (remembered per browser), and a presentation mode that hides the controls and enlarges the cards and charts for a projector.
- An auto-refresh toggle (every 30 seconds), loading skeletons, and friendly empty states so the page never crashes on a fresh database.

### Screenshots

![Hero section](docs/screenshots/01-hero.png)
![Dashboard with live status and metrics](docs/screenshots/02-dashboard.png)
![Charts: response per site and by hour](docs/screenshots/03-charts.png)
![How it works and findings](docs/screenshots/04-how-it-works.png)

Regenerate these with `python scripts/take_screenshots.py` (needs `requirements-dev.txt` and `playwright install chromium`).

For the presentation, show the site list, run the terminal monitor once, then open the website and click **Run check now**. Use the **Simulate outage** button in Sample data to show a live DOWN result. Switch to **Sample data** for the week of UTC patterns, show the Markdown report, and finish with CI and the commit history. See [DEMO.md](DEMO.md) for the five-minute walkthrough.

### Legacy Streamlit dashboard

An earlier Streamlit dashboard (`app.py`) still works and reads the same databases: `streamlit run app.py`, then open [http://localhost:8501](http://localhost:8501). The FastAPI website above is the one built for the presentation.
