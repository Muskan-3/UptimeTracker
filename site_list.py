"""Add and remove entries in sites.txt for the website's site manager."""

from monitor import SITES_PATH, load_sites

MAX_SITES = 30


class SiteListError(ValueError):
    """Raised when a site cannot be added or removed."""


def add_site_url(url, path=SITES_PATH):
    urls = load_sites(path)
    if url in urls:
        raise SiteListError("That site is already monitored.")
    if len(urls) >= MAX_SITES:
        raise SiteListError(f"Cannot monitor more than {MAX_SITES} sites.")

    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + url + "\n", encoding="utf-8", newline="")
    return urls + [url]


def remove_site_url(url, path=SITES_PATH):
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if line.strip() != url]
    if len(kept) == len(lines):
        raise SiteListError("That site is not in sites.txt.")
    path.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="")
