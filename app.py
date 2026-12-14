"""Streamlit dashboard for the Website Uptime and Performance Monitor."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import sqlite3
from time import monotonic

import pandas as pd
import streamlit as st

from checker import check_site
from dashboard_data import read_dashboard, save_round, site_history
from db import DB_PATH, DEMO_DB_PATH
from monitor import load_sites
from report import display_status, slowest_sites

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


def frame(rows):
    return pd.DataFrame.from_records([dict(row) for row in rows])


def result_style(status):
    if status == "UP":
        return "background-color: #dcfce7; color: #14532d; font-weight: 700"
    return "background-color: #fee2e2; color: #991b1b; font-weight: 700"


def show_latest(rows, has_round):
    st.subheader("Latest completed round" if has_round else "Latest check per site")
    data = frame(rows).rename(columns={
        "url": "Site", "status_code": "HTTP status", "response_ms": "Response (ms)",
        "dns_ms": "DNS (ms)", "connect_ms": "TCP connect (ms)",
    })
    data["Availability"] = data.pop("is_up").map({1: "UP", 0: "DOWN"})
    data["HTTP status"] = data["HTTP status"].astype("Int64")
    numbers = ["Response (ms)", "DNS (ms)", "TCP connect (ms)"]
    styled = data.style.map(result_style, subset=["Availability"]).format(
        {name: "{:.1f}" for name in numbers}, na_rep="—",
    )
    st.dataframe(styled, hide_index=True)


def show_site_chart(sites):
    st.subheader("Average response by site")
    data = frame(sites).dropna(subset=["avg_ms"]).rename(columns={
        "url": "Site", "avg_ms": "Response (ms)",
    })
    if data.empty:
        st.caption("No completed HTTP responses yet.")
        return
    st.bar_chart(data, x="Site", y="Response (ms)", horizontal=True,
                 sort="-Response (ms)", color="#2563a6", height=410)


def show_hour_chart(hours):
    st.subheader("Average response by hour")
    measured = {int(row["hour"]): row["avg_ms"] for row in hours if row["avg_ms"] is not None}
    if not measured:
        st.caption("No completed HTTP responses yet.")
        return
    data = pd.DataFrame({
        "Hour (UTC)": [f"{hour:02d}:00" for hour in range(24)],
        "Response (ms)": [measured.get(hour) for hour in range(24)],
    })
    chart = st.line_chart if len(measured) > 1 else st.scatter_chart
    chart(data, x="Hour (UTC)", y="Response (ms)", color="#087f73", height=320)


def show_history(path, sites):
    st.subheader("Response time history")
    url = st.selectbox("Website", [row["url"] for row in sites], key=f"history_{path.name}")
    rows = site_history(path, url)
    if not any(row["response_ms"] is not None for row in rows):
        st.caption("No completed HTTP responses for this site yet.")
        return
    data = frame(rows).rename(columns={"checked_at": "Check time", "response_ms": "Response (ms)"})
    data["Check time"] = pd.to_datetime(data["Check time"], utc=True)
    chart = st.line_chart if data["Response (ms)"].count() > 1 else st.scatter_chart
    chart(data, x="Check time", y="Response (ms)", color="#2563a6", height=300)


def show_tables(dashboard):
    slowest, statuses = st.columns(2)
    with slowest:
        st.subheader("Top 5 slowest sites")
        rows = slowest_sites(dashboard["sites"])
        if rows:
            data = frame(rows)[["url", "avg_ms"]].rename(columns={
                "url": "Site", "avg_ms": "Average response (ms)",
            })
            st.dataframe(data.round(1), hide_index=True)
        else:
            st.caption("No completed HTTP responses yet.")

    with statuses:
        st.subheader("HTTP status counts")
        st.dataframe([
            {"HTTP status": display_status(row["status_code"]), "Checks": row["check_count"]}
            for row in dashboard["statuses"]
        ], hide_index=True)

    st.subheader("Recent failures")
    if dashboard["failures"]:
        st.dataframe([
            {"Site": row["url"], "Time (UTC)": row["checked_at"],
             "HTTP status": display_status(row["status_code"]), "Error": row["error"] or "—"}
            for row in dashboard["failures"]
        ], hide_index=True)
    else:
        st.caption("No failures recorded.")


def show_findings(dashboard):
    with st.container(border=True):
        st.subheader("Findings")
        slowest = slowest_sites(dashboard["sites"])
        if slowest:
            site = slowest[0]
            st.write(f"Slowest site · {site['url']} averaged {site['avg_ms']:,.1f} ms.")
        measured = [hour for hour in dashboard["hours"] if hour["avg_ms"] is not None]
        if measured:
            slow_hour = max(measured, key=lambda hour: hour["avg_ms"])
            st.write(f"Slowest hour · {slow_hour['hour']}:00 UTC averaged {slow_hour['avg_ms']:,.1f} ms.")
        if not measured:
            st.write("No completed HTTP responses to compare yet.")
        st.write(f"Failed checks · {dashboard['metrics']['failed_checks']:,}")


def request_live_round():
    st.session_state.data_source = LIVE
    st.session_state.run_requested = True


def run_live_round():
    urls = load_sites()
    progress = st.progress(0, text=f"Checking {len(urls)} websites…")
    try:
        results = [None] * len(urls)
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = {pool.submit(check_site, url): index for index, url in enumerate(urls)}
            for finished, future in enumerate(as_completed(futures), 1):
                index = futures[future]
                results[index] = (urls[index], future.result())
                progress.progress(finished / len(urls), text=f"Checked {finished} of {len(urls)}")
        save_round(DB_PATH, results)
    finally:
        progress.empty()
    st.success(f"Saved {len(urls)} live checks.")


def render_dashboard(path, source, auto_run):
    requested = st.session_state.pop("run_requested", False)
    last_started = st.session_state.get("last_round_started")
    # Allow for small timer jitter while filtering out widget-triggered reruns.
    due = auto_run and (last_started is None or monotonic() - last_started >= 59)
    if requested or due:
        st.session_state.last_round_started = monotonic()
        try:
            run_live_round()
        except (OSError, ValueError, sqlite3.Error) as error:
            st.error(f"Could not complete the round. {error}")

    if source == SAMPLE:
        st.warning("SAMPLE DATA")

    try:
        dashboard = read_dashboard(path)
    except sqlite3.Error as error:
        st.error(f"Could not read {path.name}. {error}")
        return

    if dashboard is None:
        if source == SAMPLE:
            st.info("No sample checks yet. Run `python seed_demo_data.py --demo`, "
                    "or switch to Live data and click Run check now.")
        else:
            st.info("No live checks yet. Click Run check now or switch to Sample data.")
        return

    show_metrics(dashboard["metrics"])
    show_latest(dashboard["latest"], dashboard["has_round"])
    site_column, hour_column = st.columns(2)
    with site_column:
        show_site_chart(dashboard["sites"])
    with hour_column:
        show_hour_chart(dashboard["hours"])
    show_history(path, dashboard["sites"])
    show_tables(dashboard)
    show_findings(dashboard)


def main():
    st.set_page_config(page_title="Website Uptime Monitor", layout="wide")
    st.title("Website Uptime Monitor")
    source = st.sidebar.radio("Data source", [LIVE, SAMPLE], key="data_source")
    st.sidebar.button("Run check now", on_click=request_live_round, type="primary")
    auto_run = st.sidebar.toggle(
        "Auto-run every 60 seconds", value=False, disabled=source == SAMPLE,
        help="Run scheduled checks while this dashboard tab is open on Live data.",
    )
    auto_run = auto_run and source == LIVE
    st.sidebar.button("Refresh data", help="Reload results saved by the terminal monitor.")
    path = DB_PATH if source == LIVE else DEMO_DB_PATH

    @st.fragment(run_every=60 if auto_run else None)
    def panel():
        render_dashboard(path, source, auto_run)

    panel()


if __name__ == "__main__":
    main()
