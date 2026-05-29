"""
quantlab — web UI
=================

A thin Streamlit front-end over the quantlab engine. Nothing analytical lives
here; this file only collects inputs, calls the package, and draws results.

RUN LOCALLY
-----------
    pip install -e ".[app]"      # installs streamlit alongside the engine
    streamlit run app.py
    # opens http://localhost:8501 in your browser

DEPLOY LATER (for the engineer)
-------------------------------
See DEPLOY.md. The short version: push the repo to GitHub and point
Streamlit Community Cloud at this file. No code changes needed.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import quantlab as ql
from quantlab import metrics, plotting
from quantlab.backtest import Backtester

st.set_page_config(page_title="quantlab", page_icon="📈", layout="wide")

# ---- universes available in the dropdown -----------------------------------
UNIVERSES = {
    "Mega-cap (mixed sectors)": ql.universe.MEGACAP,
    "Healthcare": ql.universe.HEALTHCARE,
}
# warmup ~1 year of history per rebalance frequency
WARMUP = {"W-FRI": 52, "ME": 12, "QE": 4}


# ---- cached data fetch (so reruns are fast) --------------------------------
@st.cache_data(show_spinner=False)
def fetch_prices(tickers: tuple[str, ...], start: str, provider_kind: str) -> pd.DataFrame:
    return ql.get_provider(provider_kind).get_prices(list(tickers), start=start)


@st.cache_data(show_spinner=False)
def fetch_fundamentals(tickers: tuple[str, ...], provider_kind: str) -> pd.DataFrame:
    return ql.get_provider(provider_kind).get_fundamentals(list(tickers))


def make_strategy(name: str, p: dict):
    if name == "Momentum 12-1":
        return ql.strategies.momentum(lookback=p["lookback"], skip=p["skip"], top_n=p["top_n"])
    if name == "Low Volatility":
        return ql.strategies.low_volatility(lookback=p["lookback"], bottom_n=p["top_n"])
    return ql.strategies.equal_weight()


# ============================================================ SIDEBAR
st.sidebar.title("📈 quantlab")
st.sidebar.caption("Equity quant screening & backtesting")

provider_kind = st.sidebar.selectbox(
    "Data source", ["yfinance", "auto"],
    help="yfinance = free. auto = adds FMP fundamentals if an API key is set.",
)
uni_name = st.sidebar.selectbox("Universe", list(UNIVERSES.keys()))
custom = st.sidebar.text_input(
    "…or custom tickers (comma-separated)", "",
    placeholder="AAPL, MSFT, NVDA",
)
tickers = (
    [t.strip().upper() for t in custom.split(",") if t.strip()]
    if custom.strip() else UNIVERSES[uni_name]
)
start = st.sidebar.text_input("Start date", "2015-01-01")

st.sidebar.divider()
strat_name = st.sidebar.selectbox(
    "Strategy", ["Momentum 12-1", "Low Volatility", "Equal Weight"]
)
top_n = st.sidebar.slider("Holdings (top N)", 2, 20, 5)
lookback = st.sidebar.slider("Lookback (days)", 21, 504, 252, step=21)
skip = st.sidebar.slider("Skip recent (days)", 0, 63, 21, step=7)
rebalance = st.sidebar.selectbox(
    "Rebalance", ["ME", "W-FRI", "QE"],
    format_func={"ME": "Monthly", "W-FRI": "Weekly", "QE": "Quarterly"}.get,
)
cost_bps = st.sidebar.slider("Cost (bps per turnover)", 0, 100, 10, step=5)
bench_choice = st.sidebar.radio("Benchmark", ["SPY", "Equal-weight basket"])

run = st.sidebar.button("▶ Run backtest", type="primary", use_container_width=True)

st.sidebar.divider()
st.sidebar.caption("Educational tool. Not investment advice.")


# ============================================================ MAIN
st.title("Backtest & screen")

tab_bt, tab_screen = st.tabs(["📊 Backtest", "🔎 Screen"])

# ------------------------------------------------------------ BACKTEST TAB
with tab_bt:
    if not run:
        st.info("Set your options in the sidebar, then click **Run backtest**.")
    else:
        params = {"lookback": lookback, "skip": skip, "top_n": top_n}
        try:
            with st.spinner("Fetching prices…"):
                prices = fetch_prices(tuple(tickers), start, provider_kind)
                if bench_choice == "SPY":
                    benchmark = fetch_prices(("SPY",), start, provider_kind).iloc[:, 0]
                else:
                    benchmark = prices.mean(axis=1)
        except Exception as e:
            st.error(f"Data fetch failed: {e}")
            st.stop()

        bt = Backtester(
            prices, rebalance=rebalance, cost_bps=cost_bps,
            warmup=WARMUP.get(rebalance, 12), benchmark=benchmark,
        )
        result = bt.run(make_strategy(strat_name, params))
        summ = result.summary()

        # scorecard
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("CAGR", f"{summ['CAGR']:.1%}")
        c2.metric("Sharpe", f"{summ['Sharpe']:.2f}")
        c3.metric("Max Drawdown", f"{summ['Max Drawdown']:.1%}")
        c4.metric("Alpha", f"{summ.get('Alpha', float('nan')):.1%}")

        # equity + drawdown
        st.pyplot(plotting.plot_equity(result))

        col_a, col_b = st.columns([1, 1])
        with col_a:
            st.subheader("Full scorecard")
            st.dataframe(summ.round(3).rename("value"), use_container_width=True)
        with col_b:
            st.subheader("Latest holdings")
            if not result.weights.empty:
                latest = result.weights.iloc[-1]
                latest = latest[latest > 0].sort_values(ascending=False)
                st.dataframe(
                    latest.rename("weight").to_frame().style.format("{:.1%}"),
                    use_container_width=True,
                )

        # compare all three strategies on this universe
        st.subheader("Strategy comparison (same universe)")
        with st.spinner("Comparing strategies…"):
            compare = {}
            for nm in ["Momentum 12-1", "Low Volatility", "Equal Weight"]:
                r = Backtester(
                    prices, rebalance=rebalance, cost_bps=cost_bps,
                    warmup=WARMUP.get(rebalance, 12), benchmark=benchmark,
                ).run(make_strategy(nm, params))
                compare[nm] = r.summary()
        st.dataframe(pd.DataFrame(compare).round(3), use_container_width=True)

# ------------------------------------------------------------ SCREEN TAB
with tab_screen:
    st.write("Filter and rank the universe on a **current** fundamentals snapshot.")
    max_pe = st.slider("Max P/E", 5, 60, 30)
    min_roe = st.slider("Min ROE", 0.0, 0.5, 0.15, step=0.01)
    if st.button("Run screen"):
        try:
            with st.spinner("Fetching fundamentals…"):
                fund = fetch_fundamentals(tuple(tickers), provider_kind)
        except Exception as e:
            st.error(f"Fundamentals fetch failed: {e}")
            st.stop()
        screen = (
            ql.Screen()
            .filter("pe", "<", max_pe)
            .filter("roe", ">", min_roe)
            .rank(
                weights={"roe": 1.0, "gross_margin": 0.7, "pe": 0.5},
                higher_is_better={"pe": False},
            )
        )
        out = screen.run(fund)
        if out.empty:
            st.warning("No names passed the filters — loosen them and retry.")
        else:
            st.dataframe(out.round(3), use_container_width=True)
