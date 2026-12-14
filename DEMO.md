# Five-minute uptime monitor demo

Before presenting, install the requirements and run `python seed_demo_data.py --demo`. Open the GitHub Actions tab ahead of time and keep two terminals open in the project folder. Live checks depend on the network. Switch to Sample data if a round is slow, then return when it finishes.

| Time | What to show |
| --- | --- |
| 0:00–0:25 | Open `sites.txt` and show the 15 configured public sites. |
| 0:25–1:15 | Run `python monitor.py --once` in the first terminal. Point out the timestamp, HTTP status, and response time in the printed results. |
| 1:15–2:05 | Run `python -m uvicorn server:app --reload` in the second terminal and open [localhost:8000](http://localhost:8000). Click **Run check now** and show the live progress bar, the metric cards, and the status grid updating one card at a time. |
| 2:05–2:50 | Switch to **Sample data**, point out the SAMPLE DATA badge, and click **Simulate outage**. Show the red DOWN card and its entry in **Recent failures**. This probe never touches `sites.txt` or the live database. |
| 2:50–3:35 | Still in Sample data, use the UTC hour chart to show a week of patterns (the slowest hour is highlighted in amber) and pick a site in **Response history** to show its trend. Toggle **Presentation mode** to enlarge the view. |
| 3:35–4:20 | Switch back to **Live data**, run `python report.py`, and open `reports/report.md` to show its findings and failure list. |
| 4:20–5:00 | Show the passing [GitHub Actions workflow](https://github.com/Muskan-3/webiste-uptime-monitor/actions) and run `git log --oneline -35` to show the commit history. |
