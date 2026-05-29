"""Performance & risk metrics. Inputs are daily *simple* return series unless
noted. Annualization uses 252 trading days by default.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import TRADING_DAYS


def equity_curve(returns: pd.Series, initial: float = 1.0) -> pd.Series:
    """Cumulative growth of 1 unit from a daily simple-return series."""
    return initial * (1.0 + returns.fillna(0.0)).cumprod()


def total_return(returns: pd.Series) -> float:
    return float((1.0 + returns.fillna(0.0)).prod() - 1.0)


def cagr(returns: pd.Series, ppy: int = TRADING_DAYS) -> float:
    n = returns.dropna().shape[0]
    if n == 0:
        return np.nan
    growth = (1.0 + returns.fillna(0.0)).prod()
    if growth <= 0:
        return -1.0
    return float(growth ** (ppy / n) - 1.0)


def annual_volatility(returns: pd.Series, ppy: int = TRADING_DAYS) -> float:
    return float(returns.std(ddof=1) * np.sqrt(ppy))


def sharpe_ratio(returns: pd.Series, rf: float = 0.0, ppy: int = TRADING_DAYS) -> float:
    excess = returns - rf / ppy
    sd = excess.std(ddof=1)
    if not np.isfinite(sd) or sd < 1e-12:
        return np.nan
    return float(np.sqrt(ppy) * excess.mean() / sd)


def sortino_ratio(returns: pd.Series, rf: float = 0.0, ppy: int = TRADING_DAYS) -> float:
    excess = returns - rf / ppy
    downside = excess[excess < 0]
    dd = np.sqrt((downside ** 2).mean()) if len(downside) else np.nan
    if not np.isfinite(dd) or dd < 1e-12:
        return np.nan
    return float(np.sqrt(ppy) * excess.mean() / dd)


def drawdown_series(returns: pd.Series) -> pd.Series:
    eq = equity_curve(returns)
    peak = eq.cummax()
    return eq / peak - 1.0


def max_drawdown(returns: pd.Series) -> float:
    return float(drawdown_series(returns).min())


def calmar_ratio(returns: pd.Series, ppy: int = TRADING_DAYS) -> float:
    mdd = abs(max_drawdown(returns))
    if mdd == 0 or np.isnan(mdd):
        return np.nan
    return float(cagr(returns, ppy) / mdd)


def win_rate(returns: pd.Series) -> float:
    r = returns.dropna()
    r = r[r != 0]
    return float((r > 0).mean()) if len(r) else np.nan


def beta(returns: pd.Series, benchmark: pd.Series) -> float:
    df = pd.concat([returns, benchmark], axis=1).dropna()
    if df.shape[0] < 2:
        return np.nan
    cov = np.cov(df.iloc[:, 0], df.iloc[:, 1])
    return float(cov[0, 1] / cov[1, 1]) if cov[1, 1] != 0 else np.nan


def alpha(returns, benchmark, rf: float = 0.0, ppy: int = TRADING_DAYS) -> float:
    """Annualized Jensen's alpha."""
    b = beta(returns, benchmark)
    if np.isnan(b):
        return np.nan
    df = pd.concat([returns, benchmark], axis=1).dropna()
    rp = df.iloc[:, 0].mean() * ppy
    rm = df.iloc[:, 1].mean() * ppy
    return float(rp - (rf + b * (rm - rf)))


def tracking_error(returns, benchmark, ppy: int = TRADING_DAYS) -> float:
    df = pd.concat([returns, benchmark], axis=1).dropna()
    active = df.iloc[:, 0] - df.iloc[:, 1]
    return float(active.std(ddof=1) * np.sqrt(ppy))


def information_ratio(returns, benchmark, ppy: int = TRADING_DAYS) -> float:
    df = pd.concat([returns, benchmark], axis=1).dropna()
    active = df.iloc[:, 0] - df.iloc[:, 1]
    sd = active.std(ddof=1)
    if sd == 0 or np.isnan(sd):
        return np.nan
    return float(np.sqrt(ppy) * active.mean() / sd)


def summary(
    returns: pd.Series,
    benchmark: pd.Series | None = None,
    rf: float = 0.0,
    ppy: int = TRADING_DAYS,
) -> pd.Series:
    """One-stop scorecard as a labeled Series."""
    out = {
        "Total Return": total_return(returns),
        "CAGR": cagr(returns, ppy),
        "Volatility": annual_volatility(returns, ppy),
        "Sharpe": sharpe_ratio(returns, rf, ppy),
        "Sortino": sortino_ratio(returns, rf, ppy),
        "Max Drawdown": max_drawdown(returns),
        "Calmar": calmar_ratio(returns, ppy),
        "Win Rate": win_rate(returns),
    }
    if benchmark is not None:
        out.update(
            {
                "Beta": beta(returns, benchmark),
                "Alpha": alpha(returns, benchmark, rf, ppy),
                "Tracking Error": tracking_error(returns, benchmark, ppy),
                "Information Ratio": information_ratio(returns, benchmark, ppy),
            }
        )
    return pd.Series(out)
