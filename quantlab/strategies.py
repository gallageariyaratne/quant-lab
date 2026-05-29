"""Strategies are callables: ``strategy(prices_up_to_date) -> weights Series``.

They receive only the price history available *as of* the rebalance date, so by
construction they cannot peek into the future. Returned weights should be
non-negative and sum to ~1 (the backtester renormalizes defensively).
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from . import factors

Strategy = Callable[[pd.DataFrame], pd.Series]


def _equal(tickers) -> pd.Series:
    tickers = list(tickers)
    if not tickers:
        return pd.Series(dtype=float)
    return pd.Series(1.0 / len(tickers), index=tickers)


def equal_weight(tickers=None) -> Strategy:
    """Hold an equal-weight basket (all available names, or a fixed list)."""
    def strat(prices: pd.DataFrame) -> pd.Series:
        cols = tickers if tickers is not None else prices.dropna(axis=1, how="all").columns
        valid = [c for c in cols if not np.isnan(prices[c].iloc[-1])]
        return _equal(valid)
    return strat


def momentum(lookback=252, skip=21, top_n=10, weighting="equal") -> Strategy:
    """Long the top ``top_n`` names by trailing momentum."""
    def strat(prices: pd.DataFrame) -> pd.Series:
        mom = factors.momentum(prices, lookback=lookback, skip=skip)
        if mom.empty:
            return pd.Series(dtype=float)
        picks = mom.sort_values(ascending=False).head(top_n)
        if weighting == "score":
            w = picks.clip(lower=0)
            return w / w.sum() if w.sum() > 0 else _equal(picks.index)
        return _equal(picks.index)
    return strat


def low_volatility(lookback=126, bottom_n=10) -> Strategy:
    """Long the ``bottom_n`` lowest-volatility names (low-vol anomaly)."""
    def strat(prices: pd.DataFrame) -> pd.Series:
        vol = factors.volatility(prices, lookback=lookback)
        if vol.empty:
            return pd.Series(dtype=float)
        picks = vol.sort_values(ascending=True).head(bottom_n)
        return _equal(picks.index)
    return strat


def factor_strategy(
    score_func: Callable[[pd.DataFrame], pd.Series],
    top_n: int = 10,
    weighting: str = "equal",
) -> Strategy:
    """Generic: rank by any point-in-time score function, hold the top names.

    ``score_func`` takes a price slice and returns a Series (higher = better).
    """
    def strat(prices: pd.DataFrame) -> pd.Series:
        score = score_func(prices).dropna()
        if score.empty:
            return pd.Series(dtype=float)
        picks = score.sort_values(ascending=False).head(top_n)
        if weighting == "score":
            w = picks.clip(lower=0)
            return w / w.sum() if w.sum() > 0 else _equal(picks.index)
        return _equal(picks.index)
    return strat
