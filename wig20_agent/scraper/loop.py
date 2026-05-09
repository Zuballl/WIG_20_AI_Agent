import time

from wig20_agent.scraper.service import run_scraper_once


def run_forever(interval_seconds: int = 60):
    time.sleep(5)
    while True:
        try:
            count = run_scraper_once()
            print(f"[SCRAPER] Saved data for {count} companies.")
        except Exception as exc:
            print(f"[SCRAPER] Error: {exc}")
        time.sleep(interval_seconds)
