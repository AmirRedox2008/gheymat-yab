from __future__ import annotations

"""منابع داده زنده: CoinGecko برای کریپتو و TGJU برای طلا/سکه/دلار.

هر تابع dict برمی‌گرداند: {symbol: {"price": ..., "change24h": ..., "source": ...}}
در صورت قطعی کامل، services.py به حالت شبیه‌سازی برمی‌گردد.
"""

import logging
import random

import httpx

logger = logging.getLogger(__name__)

ASSETS: list[dict] = [
    # anchor فقط برای شروعِ seed در حالت آفلاین استفاده می‌شود
    {"symbol": "BTC", "name_fa": "بیت‌کوین", "kind": "crypto", "unit": "USD", "decimals": 0,
     "color": "#f7931a", "sort_order": 1, "anchor": 57308.0, "daily_vol": 0.032,
     "coingecko_id": "bitcoin", "tgju_key": "crypto-bitcoin"},
    {"symbol": "ETH", "name_fa": "اتریوم", "kind": "crypto", "unit": "USD", "decimals": 1,
     "color": "#8b5cf6", "sort_order": 2, "anchor": 1610.0, "daily_vol": 0.040,
     "coingecko_id": "ethereum", "tgju_key": "crypto-ethereum"},
    {"symbol": "USD_IRT", "name_fa": "دلار آمریکا", "kind": "currency", "unit": "Toman", "decimals": 0,
     "color": "#10b981", "sort_order": 3, "anchor": 292365.0, "daily_vol": 0.006,
     "tgju_key": "price_dollar_rl"},
    {"symbol": "GOLD18", "name_fa": "طلای ۱۸ عیار", "kind": "gold", "unit": "Toman", "decimals": 0,
     "color": "#eab308", "sort_order": 4, "anchor": 25218400.0, "daily_vol": 0.007,
     "tgju_key": "geram18"},
    {"symbol": "SEKE", "name_fa": "سکه امامی", "kind": "coin", "unit": "Toman", "decimals": 0,
     "color": "#f43f5e", "sort_order": 5, "anchor": 260885000.0, "daily_vol": 0.009,
     "tgju_key": "sekee"},
]

QUOTE = dict  # {symbol: {"price": float, "change24h": float|None, "source": str}}


def _to_float(raw: str) -> float | None:
    try:
        return float(str(raw).replace(",", ""))
    except (TypeError, ValueError):
        return None


def fetch_coingecko() -> QUOTE:
    out: QUOTE = {}
    ids = ",".join(a["coingecko_id"] for a in ASSETS if a.get("coingecko_id"))
    url = (
        "https://api.coingecko.com/api/v3/simple/price"
        f"?ids={ids}&vs_currencies=usd&include_24hr_change=true"
    )
    try:
        with httpx.Client(timeout=10) as client:
            res = client.get(url)
            res.raise_for_status()
            data = res.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("coingecko fetch failed: %s", exc)
        return out
    for a in ASSETS:
        entry = data.get(a.get("coingecko_id") or "")
        if entry and isinstance(entry.get("usd"), (int, float)):
            out[a["symbol"]] = {
                "price": float(entry["usd"]),
                "change24h": entry.get("usd_24h_change"),
                "source": "coingecko",
            }
    return out


def fetch_tgju() -> QUOTE:
    """قیمت طلا/سکه/دلار — مقادیر tgju ریال است، برای تومان تقسیم بر ۱۰."""
    out: QUOTE = {}
    try:
        with httpx.Client(timeout=10) as client:
            res = client.get("https://call.tgju.org/ajax.json")
            res.raise_for_status()
            current = res.json().get("current", {})
    except Exception as exc:  # noqa: BLE001
        logger.warning("tgju fetch failed: %s", exc)
        return out
    for a in ASSETS:
        raw = current.get(a.get("tgju_key") or "")
        if not isinstance(raw, dict):
            continue
        price = _to_float(raw.get("p"))
        if price is None or price <= 0:
            continue
        if a["unit"] == "Toman":
            price /= 10.0
        out[a["symbol"]] = {
            "price": price,
            "change24h": raw.get("dp"),
            "source": "tgju",
        }
    return out


def demo_step(last_price: float, cfg: dict) -> float:
    """گام تصادفی کوچک برای حالت آفلاین (قطع اینترنت)."""
    drift = (random.random() + random.random() + random.random() - 1.5) * cfg["daily_vol"] * 0.35
    return max(last_price * (1 + drift), last_price * 0.5)


def fetch_all_quotes() -> tuple[QUOTE, str]:
    """ترکیب منابع؛ mode برمی‌گرداند: live | demo"""
    merged: QUOTE = {}
    merged.update(fetch_coingecko())
    tg = fetch_tgju()
    # tgju اولویت دارد برای دارایی‌های ایرانی
    merged.update(tg)
    if merged:
        return merged, "live"
    return {}, "demo"
