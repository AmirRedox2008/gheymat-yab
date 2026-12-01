from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SparkPoint(BaseModel):
    t: int
    p: float


class OverviewAsset(BaseModel):
    symbol: str
    name_fa: str
    kind: str
    unit: str
    decimals: int
    color: str
    price: float
    change24h: float | None = None
    change7d: float | None = None
    rsi: float | None = None
    high7d: float | None = None
    low7d: float | None = None
    volatility: float | None = None
    source: str
    spark: list[SparkPoint]


class FiredAlert(BaseModel):
    id: int
    asset_symbol: str
    asset_name: str
    direction: str
    threshold: float
    price: float
    triggered_at: datetime


class Overview(BaseModel):
    mode: str
    fetched_at: datetime
    assets: list[OverviewAsset]
    fired_alerts: list[FiredAlert]


class HistoryPoint(BaseModel):
    t: int
    price: float
    source: str
    sma20: float | None = None
    sma50: float | None = None
    rsi14: float | None = None


class HistoryStats(BaseModel):
    high: float | None = None
    low: float | None = None
    change: float | None = None
    volatility: float | None = None
    rsi: float | None = None


class History(BaseModel):
    symbol: str
    name_fa: str
    unit: str
    decimals: int
    color: str
    days: int
    points: list[HistoryPoint]
    stats: HistoryStats


class AlertOut(BaseModel):
    id: int
    symbol: str
    asset_name: str
    unit: str
    decimals: int
    color: str
    direction: str
    threshold: float
    triggered: bool
    triggered_at: datetime | None = None
    created_at: datetime


class AlertCreate(BaseModel):
    symbol: str
    direction: str = Field(default="above", pattern="^(above|below)$")
    threshold: float = Field(gt=0)
