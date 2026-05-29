"""Event-style backtester with periodic rebalancing and transaction costs.

Mechanics
---------
* Daily holdings are tracked in dollar terms and drift with prices between
  rebalances (no implicit daily rebalancing).
* On each rebalance date the strategy is called with prices *up to and
  including* that date, returns target weights, and the book is rebalanced to
  them. Turnover-based costs are charged at ``cost_bps`` basis points.
* The first ``warmup`` rebalance dates are skipped so factors have history.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import metrics
from .config import DEFAULT_COST_BPS, DEFAULT_RISK_FREE
from .strategies import Strategy


@dataclass
class BacktestResult:
    equity: pd.Series
    returns: pd.Series
    weights: pd.DataFrame
    turnover: pd.Series
    benchmark: pd.Series | None = None
    rf: float = DEFAULT_RISK_FREE

    def summary(self) -> pd.Series:
        bench_ret = self.benchmark.pct_change().dropna() if self.benchmark is not None else None
        return metrics.summary(self.returns, bench_ret, rf=self.rf)

    def plot(self, ax=None):
        from . import plotting

        return plotting.plot_equity(self, ax=ax)


class Backtester:
    def __init__(
        self,
        prices: pd.DataFrame,
        rebalance: str = "ME",
        cost_bps: float = DEFAULT_COST_BPS,
        warmup: int = 12,
        benchmark: pd.Series | None = None,
        rf: float = DEFAULT_RISK_FREE,
        initial_capital: float = 1.0,
    ):
        """
        prices    : dates x tickers adjusted-close panel.
        rebalance : pandas offset alias for rebalance dates ('ME'=month-end,
                    'W-FRI', 'QE', etc.).
        cost_bps  : transaction cost per unit turnover, in basis points.
        warmup    : number of initial rebalance dates to skip (factor history).
        benchmark : optional price Series to compare against.
        """
        self.prices = prices.sort_index()
        self.daily_ret = self.prices.pct_change()
        self.rebalance = rebalance
        self.cost = cost_bps / 1e4
        self.warmup = warmup
        self.benchmark = benchmark
        self.rf = rf
        self.initial_capital = initial_capital

    def _rebalance_dates(self) -> pd.DatetimeIndex:
        idx = self.prices.index
        marks = self.prices.resample(self.rebalance).last().index
        # snap each period mark to the last actual trading day <= mark
        dates = []
        for m in marks:
            prior = idx[idx <= m]
            if len(prior):
                dates.append(prior[-1])
        out = pd.DatetimeIndex(sorted(set(dates)))
        return out[self.warmup:]

    def run(self, strategy: Strategy) -> BacktestResult:
        idx = self.prices.index
        reb_dates = self._rebalance_dates()
        if len(reb_dates) == 0:
            raise ValueError("No rebalance dates after warmup; extend the date range.")

        start = reb_dates[0]
        run_idx = idx[idx >= start]

        holdings = pd.Series(0.0, index=self.prices.columns)  # dollar holdings
        value = self.initial_capital
        cur_weights = pd.Series(0.0, index=self.prices.columns)

        eq_vals, eq_dates = [], []
        weight_hist, turnover_hist = {}, {}
        reb_set = set(reb_dates)

        for i, day in enumerate(run_idx):
            # 1) drift holdings with the day's return (skip the very first day)
            if i > 0:
                r = self.daily_ret.loc[day].reindex(holdings.index).fillna(0.0)
                holdings = holdings * (1.0 + r)
                value = holdings.sum()

            # 2) rebalance if today is a rebalance date
            if day in reb_set:
                target = strategy(self.prices.loc[:day]).fillna(0.0)
                target = target.reindex(self.prices.columns).fillna(0.0)
                tot = target.sum()
                if tot > 0:
                    target = target / tot  # defensive renormalize
                turnover = float((target - cur_weights).abs().sum())
                value *= (1.0 - self.cost * turnover)
                holdings = target * value
                cur_weights = target
                weight_hist[day] = target[target > 0]
                turnover_hist[day] = turnover

            eq_vals.append(value)
            eq_dates.append(day)

        equity = pd.Series(eq_vals, index=pd.DatetimeIndex(eq_dates), name="equity")
        rets = equity.pct_change().fillna(0.0)
        weights = pd.DataFrame(weight_hist).T.fillna(0.0)
        turnover = pd.Series(turnover_hist).sort_index()

        bench = None
        if self.benchmark is not None:
            bench = self.benchmark.reindex(equity.index).ffill()
            bench = bench / bench.iloc[0] * self.initial_capital

        return BacktestResult(equity, rets, weights, turnover, benchmark=bench, rf=self.rf)
