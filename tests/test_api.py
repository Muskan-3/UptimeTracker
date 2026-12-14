from datetime import datetime, timezone

from fastapi.testclient import TestClient

from checker import CheckResult
from dashboard_data import save_round
import server

SITE = "https://example.com"
OTHER_SITE = "https://python.org"
FIRST = CheckResult("2026-01-01T12:00:00+00:00", 200, 100, is_up=1)
FAILED = CheckResult("2026-01-01T12:05:00+00:00", error="Timeout")

client = TestClient(server.app)


def test_summary_on_empty_database(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "empty.db")

    response = client.get("/api/summary")

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "total_checks": 0, "uptime_pct": None, "avg_response_ms": None, "failed_checks": 0,
        "sites_up": 0, "sites_down": 0, "last_checked_at": None, "mode": "live", "is_demo": False,
    }


def test_sites_list_reports_latest_result_and_uptime(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    recent_up = CheckResult(now, 200, 100, is_up=1)
    recent_down = CheckResult(now, error="Timeout")
    db_path = tmp_path / "sites.db"
    save_round(db_path, [(SITE, recent_up), (OTHER_SITE, recent_down)])
    monkeypatch.setattr(server, "DB_PATH", db_path)

    response = client.get("/api/sites")

    assert response.status_code == 200
    rows = {row["url"]: row for row in response.json()}
    assert rows[SITE]["is_up"] == 1
    assert rows[SITE]["response_ms"] == 100
    assert rows[SITE]["uptime_24h"] == 100.0
    assert rows[OTHER_SITE]["is_up"] == 0


def test_add_site_rejects_private_and_local_addresses():
    for url in ("http://localhost:8000", "http://192.168.1.1", "http://127.0.0.1"):
        response = client.post("/api/sites", json={"url": url})
        assert response.status_code == 400, url


def test_add_site_rejects_bad_scheme():
    response = client.post("/api/sites", json={"url": "ftp://example.com"})
    assert response.status_code == 400


def test_export_csv(tmp_path, monkeypatch):
    db_path = tmp_path / "export.db"
    save_round(db_path, [(SITE, FIRST)])
    monkeypatch.setattr(server, "DB_PATH", db_path)

    response = client.get("/api/export.csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    lines = response.text.strip().splitlines()
    assert lines[0] == "url,checked_at,status_code,response_ms,dns_ms,connect_ms,is_up,error"
    assert lines[1].startswith(SITE)


def test_site_history_returns_404_for_unknown_site(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "history.db")

    response = client.get("/api/sites/999/history")

    assert response.status_code == 404


def test_mode_switch_and_demo_only_endpoints(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DEMO_DB_PATH", tmp_path / "demo.db")
    client = TestClient(server.app)

    assert client.post("/api/mode", json={"mode": "demo"}).json() == {"mode": "demo"}
    assert client.get("/api/summary").json()["is_demo"] is True
    assert TestClient(server.app).get("/api/mode").json() == {"mode": "live"}
    assert client.post("/api/check-now").status_code == 409

    assert client.post("/api/mode", json={"mode": "live"}).json() == {"mode": "live"}
    assert client.post("/api/demo/simulate-failure").status_code == 409


def test_hosted_dashboard_seeds_sample_data_on_first_visit(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "HOSTED", True)
    monkeypatch.setattr(server, "DEMO_DB_PATH", tmp_path / "demo.db")
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "uptime.db")
    monkeypatch.setattr(server, "load_sites", lambda _: [SITE, OTHER_SITE])
    client = TestClient(server.app, base_url="https://dashboard.test")

    assert client.get("/api/mode").json() == {"mode": "demo"}
    summary = client.get("/api/summary").json()
    assert summary["is_demo"] is True
    assert summary["total_checks"] == 336
    assert len(client.get("/api/sites").json()) == 2
    assert len(client.get("/api/hourly").json()) == 24
    assert client.get("/api/summary").json()["total_checks"] == 336

    client.post("/api/mode", json={"mode": "live"})
    assert client.get("/api/summary").json()["total_checks"] == 0
    assert client.get("/api/summary").json()["is_demo"] is False
