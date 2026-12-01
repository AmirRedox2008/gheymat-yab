from __future__ import annotations

"""لایه سرویس: seed اولیه، رفرش قیمت، ارزیابی هشدارها و ساخت payload ها."""


import logging
import random
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import indicators as ind
from .config import get_settings
from .models import Alert, Asset, Meta, PricePoint
from .schemas import (
    AlertOut,
    FiredAlert,
    History,
    HistoryPoint,
    HistoryStats,
    Overview,
    OverviewAsset,
    SparkPoint,
)
from .sources import ASSETS, demo_step, fetch_all_quotes

logger = logging.getLogger(__name__)

SEED_DAYS = 120
REFRESH_MIN_SECONDS = 45


# ---------------------------------------------------------------- seed


def _random_walk(cfg: dict, end_price: float, days: int) -> np.ndarray:
    """راه‌رفتن تصادفی روزانه که دقیقاً روی قیمت پایانی می‌نشیند."""
    rng = np.random.default_rng(abs(hash(cfg["symbol"])) % 2**32)
    steps = rng.normal(0, cfg["daily_vol"], days)
    prices = end_price * np.cumprod(1 + steps)
    prices *= end_price / prices[-1]
    return prices


def ensure_seed(db: Session) -> None:
    if db.scalar(select(Asset.id).limit(1)) is None:
        for cfg in ASSETS:
            db.add(
                Asset(
                    symbol=cfg["symbol"],
                    name_fa=cfg["name_fa"],
                    kind=cfg["kind"],
                    unit=cfg["unit"],
                    decimals=cfg["decimals"],
                    color=cfg["color"],
                    sort_order=cfg["sort_order"],
                )
            )
        db.commit()

    assets = db.scalars(select(Asset)).all()
    if all(len(a.points) >= SEED_DAYS for a in assets):
        return

    quotes, _mode = fetch_all_quotes()
    for row in assets:
        if len(row.points) >= SEED_DAYS:
            continue
        cfg = next(c for c in ASSETS if c["symbol"] == row.symbol)
        live = quotes.get(row.symbol)
        end_price = live["price"] if live else cfg["anchor"]
        # دیروز با اختلاف کوچک واقع‌گرایانه نسبت به قیمت زنده امروز
        yesterday = end_price * (1 + random.uniform(-0.011, 0.011))
        prices = _random_walk(cfg, yesterday, SEED_DAYS)
        now = datetime.now(timezone.utc)
        rows = [
            PricePoint(
                asset_id=row.id,
                price=float(p),
                source="seed",
                ts=now - timedelta(days=SEED_DAYS - 1 - i),
            )
            for i, p in enumerate(prices)
        ]
        db.add_all(rows)
    db.commit()
    logger.info("seed completed")


# ---------------------------------------------------------------- refresh


def refresh_market(db: Session, force: bool = False) -> dict:
    meta = db.get(Meta, "lastFetch")
    if not force and meta is not None:
        last = datetime.fromisoformat(meta.value)
        if (datetime.now(timezone.utc) - last).total_seconds() < REFRESH_MIN_SECONDS:
            mode_meta = db.get(Meta, "mode")
            return {"mode": mode_meta.value if mode_meta else "demo",
                    "fetched_at": last, "updated": 0}

    quotes, mode = fetch_all_quotes()
    settings = get_settings()
    now = datetime.now(timezone.utc)
    updated = 0

    for row in db.scalars(select(Asset)).all():
        cfg = next(c for c in ASSETS if c["symbol"] == row.symbol)
        last_point = row.points[-1] if row.points else None
        quote = quotes.get(row.symbol)
        if quote and quote["price"] > 0:
            db.add(PricePoint(asset_id=row.id, price=quote["price"],
                              source=quote["source"], ts=now))
            updated += 1
        elif settings.allow_demo_fallback:
            base = last_point.price if last_point else cfg["anchor"]
            if last_point and (now - last_point.ts.replace(tzinfo=timezone.utc)).total_seconds() < 60:
                continue
            db.add(PricePoint(asset_id=row.id, price=demo_step(base, cfg),
                              source="demo", ts=now))
            updated += 1

    db.merge(Meta(key="lastFetch", value=now.isoformat()))
    db.merge(Meta(key="mode", value=mode))
    db.commit()
    return {"mode": mode, "fetched_at": now, "updated": updated}


def evaluate_alerts(db: Session) -> list[FiredAlert]:
    fired: list[FiredAlert] = []
    alerts = db.scalars(select(Alert).where(Alert.triggered.is_(False))).all()
    for alert in alerts:
        latest = (
            db.scalars(
                select(PricePoint)
                .where(PricePoint.asset_id == alert.asset_id)
                .order_by(PricePoint.ts.desc())
                .limit(1)
            ).first()
        )
        if latest is None:
            continue
        hit = latest.price >= alert.threshold if alert.direction == "above" else latest.price <= alert.threshold
        if hit:
            alert.triggered = True
            alert.triggered_at = datetime.now(timezone.utc)
            fired.append(
                FiredAlert(
                    id=alert.id,
                    asset_symbol=alert.asset.symbol,
                    asset_name=alert.asset.name_fa,
                    direction=alert.direction,
                    threshold=alert.threshold,
                    price=latest.price,
                    triggered_at=alert.triggered_at,
                )
            )
    db.commit()
    return fired


# ---------------------------------------------------------------- payloads


def _change_over_hours(points: list[PricePoint], hours: int) -> float | None:
    if len(points) < 2:
        return None
    now = points[-1].ts
    cutoff = now - timedelta(hours=hours)
    ref = next((p.price for p in points if p.ts >= cutoff), None)
    if not ref:
        return None
    return (points[-1].price - ref) / ref * 100


def get_overview(db: Session) -> Overview:
    ensure_seed(db)
    refresh = refresh_market(db)
    fired = evaluate_alerts(db)
    assets_out: list[OverviewAsset] = []

    for row in db.scalars(select(Asset).order_by(Asset.sort_order)).all():
        points = row.points[-400:]
        prices = pd.Series([p.price for p in points], dtype="float64")
        rsi_now = ind.rsi(prices, 14).iloc[-1]
        week = prices.iloc[-8:]
        assets_out.append(
            OverviewAsset(
                symbol=row.symbol,
                name_fa=row.name_fa,
                kind=row.kind,
                unit=row.unit,
                decimals=row.decimals,
                color=row.color,
                price=float(prices.iloc[-1]),
                change24h=_change_over_hours(points, 24),
                change7d=ind.pct_change_over(prices, 7),
                rsi=None if pd.isna(rsi_now) else float(rsi_now),
                high7d=float(week.max()) if len(week) else None,
                low7d=float(week.min()) if len(week) else None,
                volatility=None
                if pd.isna(ind.rolling_volatility(prices, 30).iloc[-1])
                else float(ind.rolling_volatility(prices, 30).iloc[-1]),
                source=points[-1].source if points else "seed",
                spark=[SparkPoint(t=int(p.ts.timestamp() * 1000), p=p.price)
                       for p in points[-40:]],
            )
        )

    return Overview(mode=refresh["mode"], fetched_at=refresh["fetched_at"],
                    assets=assets_out, fired_alerts=fired)


def get_history(db: Session, symbol: str, days: int) -> History | None:
    ensure_seed(db)
    refresh_market(db)
    row = db.scalar(select(Asset).where(Asset.symbol == symbol))
    if row is None:
        return None
    since = datetime.now(timezone.utc) - timedelta(days=days)
    points = [p for p in row.points if p.ts.replace(tzinfo=timezone.utc) >= since][-400:]
    if not points:
        return None

    prices = pd.Series([p.price for p in points], dtype="float64")
    s20 = ind.sma(prices, max(2, min(20, len(prices) // 4)))
    s50 = ind.sma(prices, max(3, min(50, len(prices) // 2)))
    r14 = ind.rsi(prices, 14)
    vol = ind.rolling_volatility(prices, min(30, max(2, len(prices) - 1)))

    def _f(v):
        return None if pd.isna(v) else float(v)

    return History(
        symbol=row.symbol,
        name_fa=row.name_fa,
        unit=row.unit,
        decimals=row.decimals,
        color=row.color,
        days=days,
        points=[
            HistoryPoint(
                t=int(p.ts.timestamp() * 1000),
                price=p.price,
                source=p.source,
                sma20=_f(s20.iloc[i]),
                sma50=_f(s50.iloc[i]),
                rsi14=_f(r14.iloc[i]),
            )
            for i, p in enumerate(points)
        ],
        stats=HistoryStats(
            high=float(prices.max()),
            low=float(prices.min()),
            change=ind.pct_change_over(prices, len(prices) - 1),
            volatility=_f(vol.iloc[-1]),
            rsi=_f(r14.iloc[-1]),
        ),
    )


# ---------------------------------------------------------------- alerts CRUD


def list_alerts(db: Session) -> list[AlertOut]:
    rows = db.scalars(select(Alert).order_by(Alert.created_at.desc())).all()
    return [
        AlertOut(
            id=a.id,
            symbol=a.asset.symbol,
            asset_name=a.asset.name_fa,
            unit=a.asset.unit,
            decimals=a.asset.decimals,
            color=a.asset.color,
            direction=a.direction,
            threshold=a.threshold,
            triggered=a.triggered,
            triggered_at=a.triggered_at,
            created_at=a.created_at,
        )
        for a in rows
    ]


def create_alert(db: Session, symbol: str, direction: str, threshold: float) -> AlertOut | None:
    asset = db.scalar(select(Asset).where(Asset.symbol == symbol))
    if asset is None:
        return None
    alert = Alert(asset_id=asset.id, direction=direction, threshold=threshold)
    db.add(alert)
    db.commit()
    return AlertOut(
        id=alert.id,
        symbol=asset.symbol,
        asset_name=asset.name_fa,
        unit=asset.unit,
        decimals=asset.decimals,
        color=asset.color,
        direction=alert.direction,
        threshold=alert.threshold,
        triggered=False,
        triggered_at=None,
        created_at=alert.created_at,
    )
