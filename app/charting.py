from __future__ import annotations

"""ساخت نمودار PNG با matplotlib — قیمت + SMA20/50 + پنل RSI.

نکته: برچسب‌های نمودار انگلیسی هستند چون matplotlib بدون
arabic_reshaper/python-bidi متن فارسی را درست نمایش نمی‌دهد؛
اگر بخواهی می‌توانی آن دو پکیج را اضافه کنی و متن‌ها را فارسی کنی.
"""

import io
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")  # بدون نیاز به نمایشگر
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402

from .services import get_history  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

COLOR_ACCENT = "#10b981"
COLOR_SMA20 = "#f59e0b"
COLOR_SMA50 = "#6b7280"


def render_chart_png(db: Session, symbol: str, days: int = 30) -> bytes | None:
    history = get_history(db, symbol, days)
    if history is None or not history.points:
        return None

    ts = [datetime.fromtimestamp(p.t / 1000, tz=timezone.utc) for p in history.points]
    price = [p.price for p in history.points]
    sma20 = [p.sma20 for p in history.points]
    sma50 = [p.sma50 for p in history.points]
    rsi14 = [p.rsi14 for p in history.points]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )
    fig.patch.set_facecolor("#111114")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111114")
        ax.tick_params(colors="#a1a1aa", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#3f3f46")
        ax.grid(color="#27272a", linewidth=0.6, alpha=0.8)

    ax1.plot(ts, price, color=history.color, linewidth=1.8, label="Price")
    ax1.plot(ts, sma20, color=COLOR_SMA20, linewidth=1.1, label="SMA 20")
    ax1.plot(ts, sma50, color=COLOR_SMA50, linewidth=1.1, linestyle="--", label="SMA 50")
    ax1.fill_between(ts, price, min(price), color=history.color, alpha=0.10)
    ax1.set_ylabel(f"Price ({history.unit})", color="#a1a1aa", fontsize=9)
    ax1.legend(loc="upper left", fontsize=8, framealpha=0.2, labelcolor="#d4d4d8")
    ax1.set_title(f"{history.name_fa} ({symbol}) — last {days} days",
                  color="#fafafa", fontsize=11, loc="right")

    ax2.plot(ts, rsi14, color=COLOR_ACCENT, linewidth=1.3)
    ax2.axhline(70, color="#f43f5e", linewidth=0.8, linestyle=":")
    ax2.axhline(30, color="#22c55e", linewidth=0.8, linestyle=":")
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("RSI 14", color="#a1a1aa", fontsize=9)

    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d", tz=timezone.utc))
    fig.autofmt_xdate(rotation=0)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()
