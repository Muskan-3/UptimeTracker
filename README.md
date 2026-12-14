# Website Uptime and Performance Monitor

**[Open the live website](https://webiste-uptime-monitor.vercel.app/)**

A college microproject that checks public websites, measures DNS, TCP, and HTTP response times, and stores the results in SQLite. The FastAPI dashboard shows uptime, recent failures, and response-time trends.

The hosted dashboard opens with labeled sample data. Live checks on Vercel use temporary storage. Run the project from source to keep a monitoring history.

## What you can do

- Click **Run check now** to check the websites in [sites.txt](sites.txt).
- Switch to **Sample data** to explore a week of synthetic results, or click **Simulate outage** to show a DOWN result during a presentation.
- See the [five-minute demo script](DEMO.md) for a presentation walkthrough.

## Run from source

Use Python 3.12 and run these commands from the project folder.

```bash
python -m pip install -r requirements.txt
python seed_demo_data.py --demo
python -m uvicorn server:app
```

Open the address printed by the server.

## Monitor, report, and test

```bash
python monitor.py --once
python report.py
python -m pytest -q
```

The report and charts are saved in `reports/`. For continuous checks every five minutes, run `python monitor.py --interval 300`. GitHub Actions runs the tests and a monitor smoke check on each push.
