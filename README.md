# quantlab

A small, honest toolkit for **equity quant screening and backtesting**, driven
from Jupyter notebooks. It pulls from a **mix of free and paid data** (yfinance
for prices, Financial Modeling Prep for richer fundamentals when you have a
key), and ships with a drift-aware, look-ahead-safe backtester plus a
cross-sectional screener.

> Educational/research tooling. Nothing here is investment advice, and a
> backtest is a hypothesis, not a promise.

## What's inside

- **Data layer** — one interface, three providers. `yfinance` (free prices),
  `FMP` (paid fundamentals), and a `composite` that mixes them. Local parquet
  caching so you don't re-hit the APIs while iterating.
- **Screener** (`quantlab.screen.Screen`) — hard filters (`pe < 25`, `roe > 0.15`)
  plus a weighted z-score ranking composite. For "what passes my screen today."
- **Backtester** (`quantlab.backtest.Backtester`) — periodic rebalancing,
  turnover-based transaction costs, drift-aware dollar accounting, benchmark
  comparison. Strategies only ever see prices up to the rebalance date.
- **Strategies** — momentum (12-1), low-volatility, equal-weight, and a generic
  `factor_strategy` wrapper for your own point-in-time signals.
- **Metrics** — CAGR, vol, Sharpe, Sortino, max drawdown, Calmar, win rate,
  plus beta / alpha / tracking error / information ratio vs a benchmark.
- **Tested** — `pytest` suite validating metric math and backtest invariants
  (exact single-name tracking, zero look-ahead, cost monotonicity).

## Install

```bash
git clone https://github.com/<you>/quant-lab.git
cd quant-lab
python -m venv .venv && source .venv/bin/activate
pip install -e ".[notebooks,dev]"     # editable install + jupyter + pytest
cp .env.example .env                   # optional: add an FMP_API_KEY
```

## 60-second quickstart

```python
import quantlab as ql
from quantlab.backtest import Backtester

provider = ql.get_provider("auto")                       # mix: yf + FMP
prices = provider.get_prices(ql.universe.MEGACAP, start="2012-01-01")
spy    = provider.get_prices(["SPY"], start="2012-01-01").iloc[:, 0]

bt = Backtester(prices, rebalance="ME", cost_bps=10, benchmark=spy)
result = bt.run(ql.strategies.momentum(lookback=252, skip=21, top_n=5))

result.summary()   # scorecard
result.plot()      # equity curve + drawdown
```

Then open the notebooks for the guided tour:

| Notebook | What it covers |
|---|---|
| `notebooks/01_data_quickstart.ipynb` | Connect a provider, pull prices & fundamentals |
| `notebooks/02_screening.ipynb` | Filter + rank a universe into a candidate list |
| `notebooks/03_backtest.ipynb` | Run, compare, and extend strategies |

## Web app

A point-and-click Streamlit front-end (`app.py`) wraps the same engine — pick a
universe, strategy, and parameters from a sidebar and see the equity curve,
scorecard, and strategy comparison in the browser.

```bash
pip install -e ".[app]"
streamlit run app.py        # opens http://localhost:8501
```

To put it on a public URL later, see `DEPLOY.md` (free via Streamlit Community
Cloud, or Docker for any host).

## Repo layout

```
quant-lab/
├── quantlab/
│   ├── data/              # provider interface + yfinance/FMP/composite
│   ├── factors.py         # price factors + cross-sectional helpers
│   ├── screen.py          # Screen (filters + ranking composite)
│   ├── strategies.py      # momentum, low-vol, equal-weight, custom
│   ├── backtest.py        # Backtester + BacktestResult
│   ├── metrics.py         # performance & risk metrics
│   ├── plotting.py        # equity / drawdown / weights charts
│   ├── universe.py        # baskets + live S&P 500 fetch
│   └── config.py          # env keys, cache, defaults
├── notebooks/             # 01 data · 02 screen · 03 backtest
├── tests/                 # pytest suite
└── pyproject.toml
```

## Design notes (the honest part)

These are the things that quietly break naive backtests; here's how this one
handles them:

- **No look-ahead.** On each rebalance the strategy receives only
  `prices.loc[:date]`. A test asserts the slice never extends past the
  rebalance day.
- **Screening is kept separate from backtesting.** The screener runs on a
  *current* fundamentals snapshot. Free fundamentals aren't point-in-time, so
  feeding screen output into a historical backtest would smuggle in look-ahead
  and survivorship bias. Backtests therefore use price-based signals, which are
  genuinely point-in-time.
- **Survivorship bias** still lives in your *universe* choice. Hardcoded
  baskets and today's S&P 500 list both exclude delisted names. For serious
  work, supply a historical, point-in-time constituent list.
- **Costs are a simple turnover model** (`cost_bps × turnover`). No slippage,
  market impact, borrow, or taxes. Treat results as optimistic.
- **Drift-aware accounting.** Holdings drift with prices between rebalances
  rather than secretly rebalancing daily.

## Testing

```bash
pytest -q
```

## Roadmap ideas

- Walk-forward / out-of-sample splits and parameter sweeps
- Sector-neutral and risk-parity weighting
- A fixed-income / credit module (curve, spread, carry) — a natural extension
- Point-in-time fundamentals via a paid PIT dataset
- Factor exposure / attribution reports

## Push it to GitHub

```bash
git init
git add .
git commit -m "Initial commit: quantlab screening + backtesting"
git branch -M main
git remote add origin https://github.com/<you>/quant-lab.git
git push -u origin main
```

## License

MIT — see `LICENSE`.
