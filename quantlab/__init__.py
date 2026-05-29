"""quantlab — a small, honest toolkit for equity quant screening & backtesting.

Typical flow
------------
>>> import quantlab as ql
>>> prices = ql.get_provider().get_prices(ql.universe.MEGACAP, start="2015-01-01")
>>> bt = ql.Backtester(prices, rebalance="ME", cost_bps=10,
...                    benchmark=prices.mean(axis=1))
>>> result = bt.run(ql.strategies.momentum(top_n=5))
>>> result.summary()
"""
from __future__ import annotations

from . import factors, metrics, plotting, strategies, universe
from .backtest import Backtester, BacktestResult
from .data import get_provider
from .screen import Screen

__version__ = "0.1.0"

__all__ = [
    "Backtester",
    "BacktestResult",
    "Screen",
    "get_provider",
    "factors",
    "metrics",
    "plotting",
    "strategies",
    "universe",
    "__version__",
]
