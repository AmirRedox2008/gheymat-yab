from __future__ import annotations

"""Technical indicators implemented with pandas/numpy — the classic formulas."""

import numpy as np
import pandas as pd


def sma(series: pd.Series, period: int) -> pd.Series:
    """معادل rolling(period).mean() در pandas"""
    return series.rolling(period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """RSI با هموارسازی وایلدر (ewm با alpha=1/period)"""
    diff = series.diff()
    gain = diff.clip(lower=0.0)
    loss = -diff.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    return out.fillna(100.0).where(avg_loss != 0, 100.0)


def rolling_volatility(series: pd.Series, window: int = 30) -> pd.Series:
    """انحراف معیار بازدهی روزانه (درصد) — معادل rolling(window).std()"""
    returns = series.pct_change()
    return returns.rolling(window).std() * 100


def pct_change_over(series: pd.Series, lookback: int) -> float | None:
    if len(series) <= lookback:
        return None
    before = series.iloc[-1 - lookback]
    if not before:
        return None
    return float((series.iloc[-1] - before) / before * 100)


def rsi_label(value: float | None) -> str:
    if value is None or np.isnan(value):
        return "نامشخص"
    if value >= 70:
        return "اشباع خرید"
    if value <= 30:
        return "اشباع فروش"
    return "نرمال"
