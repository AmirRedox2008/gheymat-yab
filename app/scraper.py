from __future__ import annotations

"""اسکرپر جایگزین با BeautifulSoup — وقتی API جیسون tgju در دسترس نباشد.

این ماژول نمونه‌ی استفاده از requests + bs4 در این پروژه است:

    from .scraper import scrape_tgju_html
    quotes = scrape_tgju_html()
"""


import logging

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# نمادهای موردنظر در جدول tgju: کلید -> symbol پروژه
TGJU_ROWS = {
    "price_dollar_rl": "USD_IRT",
    "geram18": "GOLD18",
    "sekee": "SEKE",
}


def _parse_html(html: str) -> dict[str, dict]:
    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, dict] = {}
    # tgju قیمت‌ها را در تگ‌هایی با attribute data-symbol نگه می‌دارد
    for row_key, symbol in TGJU_ROWS.items():
        el = soup.find(attrs={"data-symbol": row_key})
        if el is None:
            continue
        price_el = el.find(class_="info-price") or el.find("td", class_="nf")
        change_el = el.find(class_="info-change") or el.find("td", class_="nf")
        if price_el is None:
            continue
        try:
            price = float(price_el.get_text(strip=True).replace(",", ""))
        except ValueError:
            continue
        change = None
        if change_el:
            try:
                change = float(change_el.get_text(strip=True).replace(",", "").replace("%", ""))
            except ValueError:
                pass
        out[symbol] = {"price": price, "change24h": change, "source": "tgju-html"}
    return out


def scrape_tgju_html() -> dict[str, dict]:
    """اسکرپ مستقیم صفحه tgju.org — فقط به عنوان fallback."""
    try:
        with httpx.Client(timeout=12, follow_redirects=True) as client:
            res = client.get("https://www.tgju.org/")
            res.raise_for_status()
            return _parse_html(res.text)
    except Exception as exc:  # noqa: BLE001
        logger.warning("tgju html scrape failed: %s", exc)
        return {}
