"""Streamlit dashboard for the Website Uptime and Performance Monitor."""

import streamlit as st

from db import DB_PATH, DEMO_DB_PATH

LIVE = "Live data (uptime.db)"
SAMPLE = "Sample data (demo.db)"


def main():
    st.set_page_config(page_title="Website Uptime Monitor", layout="wide")
    st.title("Website Uptime Monitor")
    source = st.sidebar.radio("Data source", [LIVE, SAMPLE], key="data_source")
    path = DB_PATH if source == LIVE else DEMO_DB_PATH
    st.caption(f"Viewing {path.name}")


if __name__ == "__main__":
    main()
