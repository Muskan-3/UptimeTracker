"""Check the configured websites and save results to SQLite."""

from urllib.parse import urlsplit

from db import PROJECT_DIR

SITES_PATH = PROJECT_DIR / "sites.txt"


def load_sites(path=SITES_PATH):
    urls = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        url = line.strip()
        if not url or url.startswith("#"):
            continue
        try:
            target = urlsplit(url)
            port = target.port
            if target.scheme not in {"http", "https"} or not target.hostname or port == 0:
                raise ValueError
        except ValueError:
            raise ValueError(f"{path.name}, line {line_number}: expected an HTTP(S) URL") from None
        urls.append(url)
    if not urls:
        raise ValueError(f"{path.name} has no website URLs.")
    return urls
