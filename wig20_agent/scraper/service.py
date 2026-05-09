import requests

from wig20_agent.db.updater import insert
from wig20_agent.scraper.parser import parse_quotes_page

WIG20_URL = "https://www.bankier.pl/inwestowanie/profile/quote.html?symbol=WIG20"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/115.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7",
}


def run_scraper_once() -> int:
    response = requests.get(WIG20_URL, headers=HEADERS, timeout=10)
    response.raise_for_status()

    records = parse_quotes_page(response.text)
    if records:
        symbols = [record.symbol for record in records]
        values = [record.price for record in records]
        marketcaps = [record.market_cap for record in records]
        insert(values, symbols, marketcaps)
        return len(records)
    return 0
