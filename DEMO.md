# Five-minute uptime monitor demo

Before presenting, install the requirements and run `python seed_demo_data.py --demo`. Open the GitHub Actions tab ahead of time and keep two terminals open in the project folder. Live checks depend on the network. Switch to the sample view if a round is slow, then return when it finishes.

| Time | What to show |
| --- | --- |
| 0:00–0:25 | Open `sites.txt` and show the 15 configured public sites. |
| 0:25–1:15 | Run `python monitor.py --once` in the first terminal. Point out the timestamp, HTTP status, and response time in the printed results. |
| 1:15–2:05 | Run `streamlit run app.py` in the second terminal and open [localhost:8501](http://localhost:8501). Select **Live data**, click **Run check now**, and show the metric cards and latest completed round. |
| 2:05–2:50 | In the first terminal, run `python demo_failure.py --demo-failure --database live`. Click **Refresh data** in Streamlit to show the red DOWN row and its entry in **Recent failures**. These two probes are separate from `sites.txt`. |
| 2:50–3:35 | Switch to **Sample data**. Point out the SAMPLE DATA banner and use the UTC hour chart to show a week of patterns. Pick a site to show its response history. |
| 3:35–4:20 | Run `python report.py`. Open `reports/report.md` and show its findings and failure list. |
| 4:20–5:00 | Show the passing [GitHub Actions workflow](https://github.com/Muskan-3/webiste-uptime-monitor/actions) and run `git log --oneline -25` to show the commit history. |
