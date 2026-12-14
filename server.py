"""FastAPI website for the uptime monitor: reuses checker.py and db.py."""

import csv
import io
import json
import os
from contextlib import closing
from pathlib import Path
from tempfile import gettempdir
from typing import Annotated, Literal

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from checker import check_site
from dashboard_data import dashboard_metrics, site_overview, site_series, sites_up_down
from db import DB_PATH, DEMO_DB_PATH, PROJECT_DIR, add_site, connect, initialize, insert_check, record_round
from demo_failure import simulate_failure
from monitor import SITES_PATH, load_sites
from report import failures, findings, hourly_statistics, site_statistics, slowest_sites, status_counts
from seed_demo_data import seed_database
from site_list import SiteListError, add_site_url, remove_site_url
from url_safety import UnsafeURLError, validate_public_url

app = FastAPI(title="Website Uptime and Performance Monitor")

HOSTED = os.environ.get("VERCEL") == "1"
if HOSTED:
    storage = Path(gettempdir()) / "uptime-monitor"
    storage.mkdir(exist_ok=True)
    DB_PATH = Path(os.environ.get("UPTIME_DB_PATH", storage / "uptime.db"))
    DEMO_DB_PATH = storage / "demo.db"

Mode = Literal["live", "demo"]


def current_mode(uptime_mode: Annotated[str | None, Cookie()] = None) -> Mode:
    if uptime_mode in ("live", "demo"):
        return uptime_mode
    return "demo" if HOSTED else "live"


def current_db_path(mode: Annotated[Mode, Depends(current_mode)]) -> Path:
    return DB_PATH if mode == "live" else DEMO_DB_PATH


SelectedMode = Annotated[Mode, Depends(current_mode)]
SelectedDatabase = Annotated[Path, Depends(current_db_path)]


def open_db(path):
    initialize(path)
    if HOSTED and path == DEMO_DB_PATH:
        with closing(connect(path)) as connection:
            has_checks = connection.execute("SELECT 1 FROM checks LIMIT 1").fetchone()
        if not has_checks:
            seed_database(path, load_sites(SITES_PATH))
    return connect(path)


class SiteCreate(BaseModel):
    url: str


class ModeUpdate(BaseModel):
    mode: Mode


@app.get("/api/mode")
def get_mode(mode: SelectedMode):
    return {"mode": mode}


@app.post("/api/mode")
def set_mode(update: ModeUpdate, response: Response):
    response.set_cookie("uptime_mode", update.mode, httponly=True, secure=HOSTED)
    return {"mode": update.mode}


@app.get("/api/summary")
def get_summary(path: SelectedDatabase, mode: SelectedMode):
    with closing(open_db(path)) as connection:
        metrics = dashboard_metrics(connection)
        counts = sites_up_down(connection)
    return {
        "total_checks": metrics["total_checks"],
        "uptime_pct": metrics["uptime"],
        "avg_response_ms": metrics["avg_ms"],
        "failed_checks": metrics["failed_checks"],
        "sites_up": counts["up_now"],
        "sites_down": counts["down_now"],
        "last_checked_at": counts["last_checked_at"],
        "mode": mode,
        "is_demo": mode == "demo",
    }


@app.get("/api/sites")
def get_sites(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        rows = site_overview(connection)
    return [dict(row) for row in rows]


@app.get("/api/sites/{site_id}/history")
def get_site_history(site_id: int, path: SelectedDatabase, hours: int = 24, limit: int | None = None):
    with closing(open_db(path)) as connection:
        site = connection.execute("SELECT url FROM sites WHERE id = ?", (site_id,)).fetchone()
        if site is None:
            raise HTTPException(status_code=404, detail="Site not found.")
        rows = site_series(connection, site_id, hours=hours, limit=limit)
    return {"url": site["url"], "points": [dict(row) for row in rows]}


@app.get("/api/hourly")
def get_hourly(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        rows = hourly_statistics(connection)
    return [dict(row) for row in rows]


@app.get("/api/site-averages")
def get_site_averages(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        rows = site_statistics(connection)
    return [dict(row) for row in rows]


@app.get("/api/slowest")
def get_slowest(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        sites = site_statistics(connection)
    return [dict(row) for row in slowest_sites(sites)]


@app.get("/api/failures")
def get_failures(path: SelectedDatabase, limit: int = 20):
    with closing(open_db(path)) as connection:
        rows = failures(connection, limit=limit)
    return [dict(row) for row in rows]


@app.get("/api/status-codes")
def get_status_codes(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        rows = status_counts(connection)
    return [dict(row) for row in rows]


@app.get("/api/findings")
def get_findings(path: SelectedDatabase):
    with closing(open_db(path)) as connection:
        sites = site_statistics(connection)
        hours = hourly_statistics(connection)
        failed = failures(connection)
    return {"lines": findings(slowest_sites(sites), hours, failed)}


@app.post("/api/sites")
def post_site(site: SiteCreate):
    if HOSTED:
        raise HTTPException(status_code=409, detail="Edit the site list on a local installation.")
    try:
        url = validate_public_url(site.url)
    except UnsafeURLError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None

    try:
        add_site_url(url)
    except SiteListError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None

    with closing(open_db(DB_PATH)) as connection, connection:
        add_site(connection, url)
    return {"url": url}


@app.delete("/api/sites/{site_id}")
def delete_site(site_id: int):
    if HOSTED:
        raise HTTPException(status_code=409, detail="Edit the site list on a local installation.")
    with closing(open_db(DB_PATH)) as connection:
        row = connection.execute("SELECT url FROM sites WHERE id = ?", (site_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Site not found.")

    try:
        remove_site_url(row["url"])
    except SiteListError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    return {"url": row["url"]}


@app.get("/api/export.csv")
def export_csv(path: SelectedDatabase, mode: SelectedMode):
    with closing(open_db(path)) as connection:
        rows = connection.execute(
            """
            SELECT s.url, c.checked_at, c.status_code, c.response_ms, c.dns_ms,
                   c.connect_ms, c.is_up, c.error
            FROM checks AS c JOIN sites AS s ON s.id = c.site_id
            ORDER BY c.checked_at, c.id
            """
        ).fetchall()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["url", "checked_at", "status_code", "response_ms", "dns_ms", "connect_ms", "is_up", "error"])
    writer.writerows(tuple(row) for row in rows)
    buffer.seek(0)
    filename = "demo_checks.csv" if mode == "demo" else "checks.csv"
    return StreamingResponse(
        buffer, media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _check_now_events():
    try:
        urls = load_sites(SITES_PATH)
    except (OSError, ValueError) as error:
        yield f"event: error\ndata: {json.dumps(str(error))}\n\n"
        return

    with closing(open_db(DB_PATH)) as connection:
        check_ids = []
        for index, url in enumerate(urls, 1):
            result = check_site(url)
            with connection:
                site_id = add_site(connection, url)
                check_ids.append(insert_check(connection, site_id, result))
            payload = {
                "index": index, "total": len(urls), "url": url,
                "is_up": bool(result.is_up), "status_code": result.status_code,
                "response_ms": result.response_ms, "error": result.error,
            }
            yield f"event: result\ndata: {json.dumps(payload)}\n\n"
        with connection:
            record_round(connection, check_ids)
    yield "event: done\ndata: {}\n\n"


@app.post("/api/check-now")
def check_now(mode: SelectedMode):
    if mode == "demo":
        raise HTTPException(status_code=409, detail="Switch to live data to run a check.")
    return StreamingResponse(_check_now_events(), media_type="text/event-stream")


@app.post("/api/demo/simulate-failure")
def post_simulate_failure(mode: SelectedMode):
    if mode != "demo":
        raise HTTPException(status_code=409, detail="Switch to sample data to simulate an outage.")
    if HOSTED:
        seed_database(DEMO_DB_PATH, load_sites(SITES_PATH))
    results = simulate_failure(DEMO_DB_PATH)
    return [
        {"url": url, "is_up": bool(result.is_up), "status_code": result.status_code, "error": result.error}
        for url, result in results
    ]


app.mount("/", StaticFiles(directory=PROJECT_DIR / "web", html=True), name="web")
