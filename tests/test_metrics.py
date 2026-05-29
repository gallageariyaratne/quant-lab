"""Metric correctness against closed-form / hand-computed values."""
import numpy as np
import pandas as pd
import pytest

from quantlab import metrics as m


def const_returns(r=0.001, n=252):
    idx = pd.date_range("2020-01-01", periods=n, freq="B")
    return pd.Series(r, index=idx)


def test_total_return_and_cagr_constant():
    r = 0.001
    s = const_returns(r, 252)
    assert m.total_return(s) == pytest.approx((1 + r) ** 252 - 1)
    # exactly one year of trading days -> CAGR == total return
    assert m.cagr(s, ppy=252) == pytest.approx((1 + r) ** 252 - 1)


def test_no_drawdown_for_positive_constant():
    s = const_returns(0.001)
    assert m.max_drawdown(s) == pytest.approx(0.0)


def test_known_drawdown():
    # up 25% then down 20% -> trough is 1.25 * 0.8 = 1.0, dd from peak 1.25 = -0.20
    s = pd.Series([0.25, -0.20], index=pd.date_range("2020-01-01", periods=2, freq="B"))
    assert m.max_drawdown(s) == pytest.approx(-0.20)


def test_sharpe_zero_vol_is_nan():
    s = const_returns(0.001)
    assert np.isnan(m.sharpe_ratio(s))


def test_beta_alpha_self():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2020-01-01", periods=500, freq="B")
    bench = pd.Series(rng.normal(0.0004, 0.01, 500), index=idx)
    assert m.beta(bench, bench) == pytest.approx(1.0, abs=1e-9)
    assert m.alpha(bench, bench) == pytest.approx(0.0, abs=1e-9)


def test_summary_has_expected_keys():
    s = const_returns(0.0005)
    out = m.summary(s)
    for k in ["Total Return", "CAGR", "Volatility", "Sharpe", "Max Drawdown"]:
        assert k in out.index
