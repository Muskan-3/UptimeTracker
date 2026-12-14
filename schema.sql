CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY,
    url TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY,
    site_id INTEGER NOT NULL REFERENCES sites(id),
    checked_at TEXT NOT NULL,
    status_code INTEGER,
    response_ms REAL,
    dns_ms REAL,
    connect_ms REAL,
    is_up INTEGER NOT NULL CHECK (is_up IN (0, 1)),
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_checks_site_time ON checks(site_id, checked_at);
