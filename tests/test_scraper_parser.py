from wig20_agent.scraper.parser import parse_quotes_page


def test_parse_quotes_page_extracts_quote_records() -> None:
    html = """
    <table>
      <tr><td><a href='?symbol=WIG20'>WIG20</a></td><td>2 500,10</td></tr>
      <tr><td><a href='?symbol=PKN'>PKN</a></td><td>62,15</td></tr>
      <tr><td><a href='?symbol=KGH'>KGH</a></td><td>120,05</td></tr>
    </table>
    """

    records = parse_quotes_page(html)

    assert len(records) == 2
    assert records[0].symbol == "PKN"
    assert records[0].price == 62.15
    assert records[0].market_cap == 62150000
