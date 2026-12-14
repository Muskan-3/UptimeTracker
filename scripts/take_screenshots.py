"""Start the website in demo mode and save presentation screenshots with Playwright."""

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = PROJECT_DIR / "docs" / "screenshots"
BASE_URL = "http://127.0.0.1:8099"


def wait_for_server(url, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(url, timeout=1)
            return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "Playwright is not installed. Run `pip install -r requirements-dev.txt` "
            "and `playwright install chromium`, then re-run this script. Skipping screenshots."
        )
        return

    subprocess.run(
        [sys.executable, str(PROJECT_DIR / "seed_demo_data.py"), "--demo"],
        cwd=PROJECT_DIR, check=True,
    )

    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--port", "8099"],
        cwd=PROJECT_DIR,
    )
    try:
        if not wait_for_server(f"{BASE_URL}/api/mode"):
            raise RuntimeError("Server did not start in time.")

        urllib.request.urlopen(urllib.request.Request(
            f"{BASE_URL}/api/mode", data=b'{"mode": "demo"}',
            headers={"Content-Type": "application/json"}, method="POST",
        ))

        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(SCREENSHOTS_DIR / "01-hero.png"))

            page.locator("#dashboard").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SCREENSHOTS_DIR / "02-dashboard.png"))

            page.locator("#chart-sites").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SCREENSHOTS_DIR / "03-charts.png"))

            page.locator("#how-it-works").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SCREENSHOTS_DIR / "04-how-it-works.png"))

            browser.close()

        print(f"Saved screenshots to {SCREENSHOTS_DIR}")
        for file in sorted(SCREENSHOTS_DIR.glob("*.png")):
            print(f" - {file.name}")
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
