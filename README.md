# Website Uptime and Performance Monitor

This Python microproject checks public websites, records uptime and timing measurements in SQLite, and produces a Markdown report and two charts.

[Open the live dashboard](http://localhost:8501) on the computer running Streamlit. See [Live demo](#live-demo) for startup commands.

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


## Sample data

```bash
python seed_demo_data.py --demo
python report.py --demo
```

The seed command replaces the synthetic rows in `demo.db` with 168 hourly rounds, for seven days of SAMPLE data. The demo report and charts are labeled and written under `demo_reports/`.

## Docker

```bash
docker build -t uptime-monitor .
docker run --rm --mount type=volume,source=uptime-data,target=/data uptime-monitor --once
docker run --rm -it --mount type=volume,source=uptime-data,target=/data uptime-monitor --interval 300
```

Both runs store `uptime.db` in the named volume. To generate the report on the host, use a bind mount in place of the named volume. In PowerShell, this mounts the project directory so the database is available to the local report command.

```powershell
docker run --rm --mount "type=bind,source=$PWD,target=/data" uptime-monitor --once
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


## Live demo

Install the requirements, prepare the sample data, and start Streamlit from this project folder.

```bash
python -m pip install -r requirements.txt
python seed_demo_data.py --demo
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) on the computer running Streamlit. In the sidebar, select **Live data (uptime.db)** or **Sample data (demo.db)**. **Run check now** checks every entry in `sites.txt`, saves the completed round to the live database, and shows it on the dashboard. Use **Refresh data** to show results from a separate terminal. **Auto-run every 60 seconds** starts scheduled live checks while the dashboard tab is open and Live data is selected. It starts switched off.

For the presentation, show the site list, run the terminal monitor once, then open the dashboard and run another check. Use `python demo_failure.py --demo-failure --database live` to record the two demonstration probes and click **Refresh data**. Switch to **Sample data** for the week of UTC patterns, show the Markdown report, and finish with CI and the commit history. See [DEMO.md](DEMO.md) for the five-minute walkthrough.

**Screenshot placeholder** — Add a screenshot here showing the metric cards, the latest-round table, and the two overview charts.
