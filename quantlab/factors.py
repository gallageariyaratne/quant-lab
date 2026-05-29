"""Factor signals.

Two flavors:
* Price-based, point-in-time series factors (momentum, low-vol, trend) used by
  the backtester — they only look backward, so they're safe to compute on a
  historical price slice.
* Cross-sectional helpers (zscore, rank, winsorize, composite) used by the
  screener to combine multiple metrics into a single ranking.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---- price-based factors (operate on a dates x tickers price panel) --------
def returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Daily simple returns."""
    return prices.pct_change()


def momentum(prices: pd.DataFrame, lookback: int = 252, skip: int = 21) -> pd.Series:
    """Trailing total return over ``lookback`` days, skipping the most recent
    ``skip`` days (classic 12-1 month momentum). Returns the latest cross
    section as a Series indexed by ticker.
    """
    window = prices.iloc[-(lookback + skip):]
    if window.shape[0] < lookback // 2:
        return pd.Series(dtype=float)
    start = window.iloc[0]
    end = window.iloc[-skip - 1] if skip > 0 else window.iloc[-1]
    return (end / start - 1.0).dropna()


def volatility(prices: pd.DataFrame, lookback: int = 126) -> pd.Series:
    """Trailing annualized volatility (lower = the low-vol anomaly)."""
    rets = prices.pct_change().iloc[-lookback:]
    return (rets.std(ddof=1) * np.sqrt(252)).dropna()


def trend(prices: pd.DataFrame, short: int = 50, long: int = 200) -> pd.Series:
    """Ratio of short to long moving average minus 1 (>0 = uptrend)."""
    s = prices.rolling(short).mean().iloc[-1]
    l = prices.rolling(long).mean().iloc[-1]
    return (s / l - 1.0).dropna()


# ---- cross-sectional helpers (operate on a Series/DataFrame cross section) --
def winsorize(s: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    lo, hi = s.quantile(lower), s.quantile(upper)
    return s.clip(lower=lo, upper=hi)


def zscore(s: pd.Series, winsor: bool = True) -> pd.Series:
    x = winsorize(s) if winsor else s
    sd = x.std(ddof=1)
    if sd == 0 or np.isnan(sd):
        return pd.Series(0.0, index=s.index)
    return (x - x.mean()) / sd


def rank_pct(s: pd.Series, ascending: bool = True) -> pd.Series:
    """Percentile rank in [0, 1]."""
    return s.rank(ascending=ascending, pct=True)


def composite(
    df: pd.DataFrame,
    weights: dict[str, float],
    higher_is_better: dict[str, bool] | None = None,
) -> pd.Series:
    """Weighted z-score composite across columns of ``df``.

    ``weights`` maps column -> weight. ``higher_is_better`` flips the sign for
    metrics where smaller is preferable (e.g. P/E, volatility). Columns default
    to higher-is-better=True.
    """
    higher_is_better = higher_is_better or {}
    score = pd.Series(0.0, index=df.index)
    for col, w in weights.items():
        if col not in df.columns:
            continue
        z = zscore(df[col].astype(float))
        if not higher_is_better.get(col, True):
            z = -z
        score = score.add(w * z, fill_value=0.0)
    return score
