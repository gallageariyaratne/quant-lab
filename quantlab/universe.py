"""Stock universes to screen / backtest against.

Includes a few hardcoded baskets (offline-safe) plus a helper to pull live
S&P 500 constituents from Wikipedia. A healthcare/pharma basket is included as
a ready-made starting point.
"""
from __future__ import annotations

import pandas as pd

# Large-cap, liquid healthcare names — a convenient sector starting point.
HEALTHCARE = [
    "JNJ", "UNH", "LLY", "MRK", "ABBV", "PFE", "TMO", "ABT", "DHR", "BMY",
    "AMGN", "MDT", "GILD", "CVS", "ISRG", "VRTX", "REGN", "ZTS", "BSX", "BDX",
]

# A compact, sector-diverse mega-cap set for quick experiments.
MEGACAP = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "BRK-B", "JPM", "V", "XOM",
    "JNJ", "WMT", "PG", "MA", "HD", "CVX", "KO", "PEP", "COST", "MCD",
]

# Common benchmark proxies (ETFs).
BENCHMARKS = {
    "sp500": "SPY",
    "nasdaq100": "QQQ",
    "healthcare": "XLV",
    "total_market": "VTI",
}


def sp500(as_of: str | None = None) -> list[str]:
    """Fetch current S&P 500 tickers from Wikipedia (needs network).

    Tickers are normalized to the dotted form Yahoo expects (e.g. BRK.B ->
    BRK-B).
    """
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    table = pd.read_html(url)[0]
    syms = table["Symbol"].astype(str).str.replace(".", "-", regex=False)
    return sorted(syms.tolist())
