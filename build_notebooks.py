"""Generate the example notebooks. Run once: python build_notebooks.py"""
import nbformat as nbf
from pathlib import Path

OUT = Path("notebooks")
OUT.mkdir(exist_ok=True)


def nb(cells):
    n = nbf.v4.new_notebook()
    n.cells = cells
    n.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.x"},
    }
    return n


def md(s):
    return nbf.v4.new_markdown_cell(s.strip("\n"))


def code(s):
    return nbf.v4.new_code_cell(s.strip("\n"))


# ---------------------------------------------------------------- notebook 1
nb1 = nb([
    md("""
# 01 · Data Quickstart

Pull adjusted-close prices through the provider layer. The default `auto`
provider uses **yfinance for prices** and **FMP for fundamentals** when an
`FMP_API_KEY` is set (otherwise it falls back to yfinance for both).
"""),
    code("""
import quantlab as ql
import matplotlib.pyplot as plt

provider = ql.get_provider("auto")   # "yfinance" to force free-only
provider.name
"""),
    code("""
tickers = ql.universe.HEALTHCARE        # or .MEGACAP, or ql.universe.sp500()
prices = provider.get_prices(tickers, start="2015-01-01")
prices.tail()
"""),
    code("""
# normalized price chart
(prices / prices.iloc[0]).plot(figsize=(11, 5), legend=False, alpha=0.7)
plt.title("Healthcare basket — growth of 1"); plt.ylabel("x"); plt.show()
"""),
    code("""
# fundamentals snapshot (richer if an FMP key is configured)
fund = provider.get_fundamentals(tickers[:5])
fund
"""),
    md("Prices are cached locally for 12h (see `.cache/`) so re-running is fast."),
])

# ---------------------------------------------------------------- notebook 2
nb2 = nb([
    md("""
# 02 · Screening

Build a cross-sectional screen on a **current** fundamentals snapshot: hard
filters (`pe < 25`, `roe > 0.15`, ...) plus a soft ranking that combines
metrics into a single z-score composite.

> Screening uses today's data. Don't feed screen output straight into a
> backtest — that invites look-ahead/survivorship bias. Use notebook 03's
> price-based strategies for historical testing.
"""),
    code("""
import quantlab as ql

provider = ql.get_provider("auto")
tickers = ql.universe.MEGACAP
fund = provider.get_fundamentals(tickers)
fund.head()
"""),
    code("""
screen = (
    ql.Screen()
      .filter("pe", "<", 30)
      .filter("roe", ">", 0.15)
      .rank(
          weights={"roe": 1.0, "gross_margin": 0.7, "pe": 0.5},
          higher_is_better={"pe": False},   # cheaper P/E is better
      )
)
candidates = screen.run(fund, top=10)
candidates
"""),
    md("""
Tweak the filters and weights to encode your thesis. For a healthcare-focused
screen, start from `ql.universe.HEALTHCARE` and lean the composite toward
quality (ROE, margins) and reasonable valuation.
"""),
])

# ---------------------------------------------------------------- notebook 3
nb3 = nb([
    md("""
# 03 · Backtesting

Backtest **point-in-time, price-based** strategies. The engine is drift-aware
(holdings drift between rebalances), charges turnover-based transaction costs,
and never lets a strategy see the future — it only ever receives prices up to
the current rebalance date.
"""),
    code("""
import quantlab as ql
from quantlab.backtest import Backtester

provider = ql.get_provider("yfinance")
tickers = ql.universe.MEGACAP
prices = provider.get_prices(tickers, start="2012-01-01")

# benchmark: equal-weight basket (swap for SPY if you prefer)
benchmark = provider.get_prices(["SPY"], start="2012-01-01").iloc[:, 0]
"""),
    code("""
bt = Backtester(
    prices,
    rebalance="ME",     # month-end; try "W-FRI" or "QE"
    cost_bps=10,        # 10 bps per unit turnover
    warmup=12,          # skip first 12 rebalances so 12m momentum has history
    benchmark=benchmark,
)

result = bt.run(ql.strategies.momentum(lookback=252, skip=21, top_n=5))
result.summary().round(3)
"""),
    code("""
result.plot()      # equity curve (log) + drawdown panel
"""),
    code("""
from quantlab import plotting
plotting.plot_weights(result, top=10)
"""),
    md("### Compare strategies on the same universe"),
    code("""
import pandas as pd

strats = {
    "Momentum 12-1":  ql.strategies.momentum(lookback=252, skip=21, top_n=5),
    "Low Volatility": ql.strategies.low_volatility(lookback=126, bottom_n=5),
    "Equal Weight":   ql.strategies.equal_weight(),
}
table = {name: Backtester(prices, benchmark=benchmark).run(s).summary()
         for name, s in strats.items()}
pd.DataFrame(table).round(3)
"""),
    md("""
### Build your own strategy

Any callable `prices -> weights` works, and `factor_strategy` wraps a custom
point-in-time score:

```python
def my_score(prices):
    mom = ql.factors.momentum(prices, 252, 21)
    vol = ql.factors.volatility(prices, 126)
    return ql.factors.zscore(mom) - 0.5 * ql.factors.zscore(vol)

result = Backtester(prices, benchmark=benchmark).run(
    ql.strategies.factor_strategy(my_score, top_n=5)
)
```
"""),
])

for name, n in [("01_data_quickstart", nb1), ("02_screening", nb2), ("03_backtest", nb3)]:
    nbf.write(n, OUT / f"{name}.ipynb")
    print("wrote", name)
