"""Streamlit dashboard for the Website Uptime and Performance Monitor."""

import streamlit as st

from dashboard_data import read_dashboard
from db import DB_PATH, DEMO_DB_PATH

LIVE = "Live data (uptime.db)"
SAMPLE = "Sample data (demo.db)"


def show_metrics(metrics):
    columns = st.columns(4)
    columns[0].metric("Total checks", f"{metrics['total_checks']:,}", border=True)
    columns[1].metric("Overall uptime", f"{metrics['uptime']:.1f}%", border=True)
    average = metrics["avg_ms"]
    response = f"{average:,.1f} ms" if average is not None else "—"
    columns[2].metric("Avg. response time", response, border=True)
    columns[3].metric("Failed checks", f"{metrics['failed_checks']:,}", border=True)


def main():
    st.set_page_config(page_title="Website Uptime Monitor", layout="wide")
    st.title("Website Uptime Monitor")
    source = st.sidebar.radio("Data source", [LIVE, SAMPLE], key="data_source")
    path = DB_PATH if source == LIVE else DEMO_DB_PATH
    if source == SAMPLE:
        st.warning("SAMPLE DATA")

    dashboard = read_dashboard(path)
    if dashboard is None:
        if source == SAMPLE:
            st.info("No sample checks yet. Run `python seed_demo_data.py --demo`, "
                    "or switch to Live data and click Run check now.")
        else:
            st.info("No live checks yet. Click Run check now or switch to Sample data.")
        return

    show_metrics(dashboard["metrics"])


if __name__ == "__main__":
    main()
