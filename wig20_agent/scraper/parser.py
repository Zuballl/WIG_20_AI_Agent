import re

from bs4 import BeautifulSoup
from wig20_agent.scraper.models import QuoteRecord


def parse_quotes_page(html: str) -> list[QuoteRecord]:
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.find_all("tr")

    records: list[QuoteRecord] = []

    for row in rows:
        text = str(row)
        if "?symbol=" not in text:
            continue

        symbol_match = re.search(r"\?symbol=([A-Z0-9]+)", text)
        if not symbol_match:
            continue

        symbol = symbol_match.group(1)
        if symbol == "WIG20":
            continue

        value_match = re.search(r">\s*(\d+[\s\xa0]?\d*,\d+)\s*<", text)
        if not value_match:
            continue

        raw_value = value_match.group(1)
        value = raw_value.replace(",", ".").replace("\xa0", "").replace(" ", "")
        val_float = float(value)
        cap = int(val_float * 1000000)
        records.append(QuoteRecord(symbol=symbol, price=val_float, market_cap=cap))

    return records
