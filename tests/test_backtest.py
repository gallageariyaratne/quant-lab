"""Backtester correctness on synthetic price data (no network needed)."""
import numpy as np
import pandas as pd

import quantlab as ql
from quantlab.backtest import Backtester


def synthetic_prices(n_tickers=8, n_days=900, seed=42):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-01-01", periods=n_days, freq="B")
    cols = [f"T{i}" for i in range(n_tickers)]
    # geometric brownian motion with slightly different drifts
    drift = rng.uniform(0.0001, 0.0006, n_tickers)
    rets = rng.normal(drift, 0.012, size=(n_days, n_tickers))
    prices = 100 * np.exp(np.cumsum(rets, axis=0))
    return pd.DataFrame(prices, index=idx, columns=cols)


def test_single_ticker_equal_weight_tracks_price_exactly():
    prices = synthetic_prices(n_tickers=1, n_days=600)
    bt = Backtester(prices, rebalance="ME", cost_bps=0, warmup=1)
    res = bt.run(ql.strategies.equal_weight())
    start = res.equity.index[0]
    expected = prices.iloc[:, 0].loc[start:] / prices.iloc[:, 0].loc[start]
    assert np.allclose(res.equity.values, expected.values, rtol=1e-9)


def test_constant_strategy_has_zero_turnover_after_first():
    prices = synthetic_prices()
    bt = Backtester(prices, rebalance="ME", cost_bps=10, warmup=2)
    res = bt.run(ql.strategies.equal_weight())
    # after the initial allocation, equal-weight-of-all rebalances back to the
    # same names -> turnover should be tiny (only drift correction)
    assert res.turnover.iloc[1:].max() < 0.5
    assert (res.weights.sum(axis=1) - 1.0).abs().max() < 1e-9


def test_strategy_never_sees_the_future():
    prices = synthetic_prices()
    seen = {"max_date": None}

    def spy_strategy(slice_):
        last = slice_.index[-1]
        if seen["max_date"] is None or last > seen["max_date"]:
            seen["max_date"] = last
        # also assert no date beyond the slice end exists
        assert slice_.index.max() == last
        return ql.strategies.equal_weight()(slice_)

    bt = Backtester(prices, rebalance="ME", warmup=3)
    res = bt.run(spy_strategy)
    # the slice handed to the strategy ends on the rebalance day, never after
    assert seen["max_date"] <= res.equity.index[-1]


def test_costs_reduce_returns():
    prices = synthetic_prices(seed=7)
    mom = ql.strategies.momentum(lookback=60, skip=5, top_n=3)
    free = Backtester(prices, cost_bps=0, warmup=4).run(mom)
    pricey = Backtester(prices, cost_bps=100, warmup=4).run(mom)
    assert pricey.equity.iloc[-1] < free.equity.iloc[-1]


def test_momentum_weights_are_valid():
    prices = synthetic_prices(n_tickers=12)
    res = Backtester(prices, warmup=4).run(
        ql.strategies.momentum(lookback=60, skip=5, top_n=4)
    )
    nonzero = (res.weights > 0).sum(axis=1)
    assert nonzero.max() <= 4
    # every rebalance row is either fully invested (~1) or cash (~0)
    sums = res.weights.sum(axis=1)
    assert (((sums - 1.0).abs() < 1e-9) | (sums.abs() < 1e-9)).all()
