"""Capture genuine screenshots of CampusFind pages using local headless Chrome/Edge."""

import os
import subprocess
import threading
import time
import urllib.request

from werkzeug.serving import make_server

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app

SCREENSHOT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "submission", "screenshots")
)

PAGES = [
    ("01_dashboard.png", "/"),
    ("02_report_lost.png", "/report/lost"),
    ("03_report_found.png", "/report/found"),
    ("04_all_items.png", "/items?sort_by=name&algorithm=insertion"),
    ("05_search_items.png", "/search?mode=hash_id&q=CF-1002"),
    ("06_match_suggestions.png", "/matches"),
    ("07_manage_claims.png", "/claims"),
    ("08_undo_deleted.png", "/undo"),
    ("09_performance_analysis.png", "/performance"),
    ("10_about_project.png", "/about"),
]


def find_browser():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def main():
    browser = find_browser()
    if not browser:
        raise RuntimeError("No local Chrome or Edge binary found for screenshots.")

    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    port = 5059
    base_url = f"http://127.0.0.1:{port}"

    app = create_app({"TESTING": False, "AUTO_SEED": True})
    server = make_server("127.0.0.1", port, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # Wait until Flask answers
        for _ in range(30):
            try:
                urllib.request.urlopen(base_url + "/", timeout=2).read()
                break
            except Exception:
                time.sleep(0.2)

        targets = PAGES
        if len(sys.argv) > 1:
            wanted = set(sys.argv[1:])
            targets = [p for p in PAGES if p[0] in wanted]

        for filename, route in targets:
            out_path = os.path.join(SCREENSHOT_DIR, filename)
            url = base_url + route
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-extensions",
                "--hide-scrollbars",
                "--window-size=1440,960",
                f"--screenshot={out_path}",
                url,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
                print(f"OK  {filename} ({os.path.getsize(out_path):,} bytes)")
            else:
                print(f"FAIL {filename}: rc={res.returncode} err={res.stderr[:200]}")
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
