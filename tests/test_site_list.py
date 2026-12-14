import pytest

from site_list import MAX_SITES, SiteListError, add_site_url, remove_site_url


def test_add_and_remove_preserve_line_endings(tmp_path):
    path = tmp_path / "sites.txt"
    path.write_bytes(b"https://example.com\nhttps://example.org\n")

    add_site_url("https://example.net", path)
    assert path.read_bytes() == b"https://example.com\nhttps://example.org\nhttps://example.net\n"

    remove_site_url("https://example.org", path)
    assert path.read_bytes() == b"https://example.com\nhttps://example.net\n"


def test_add_site_rejects_duplicates_and_the_limit(tmp_path):
    path = tmp_path / "sites.txt"
    urls = [f"https://site{i}.example.com" for i in range(MAX_SITES)]
    path.write_text("\n".join(urls) + "\n", encoding="utf-8")

    with pytest.raises(SiteListError):
        add_site_url(urls[0], path)
    with pytest.raises(SiteListError):
        add_site_url("https://one-too-many.example.com", path)


def test_remove_site_rejects_unknown_url(tmp_path):
    path = tmp_path / "sites.txt"
    path.write_text("https://example.com\n", encoding="utf-8")

    with pytest.raises(SiteListError):
        remove_site_url("https://not-there.example.com", path)
