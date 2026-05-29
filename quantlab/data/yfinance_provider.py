"""Free data via yfinance (Yahoo Finance).

Prices are reliable; fundamentals from ``.info`` are best-effort and patchy,
which is exactly why the FMP provider exists for the fundamental side.
"""
from __future__ import annotations

from typing import Iterable

import pandas as pd

from . import cache
from .base import DataProvider


class YFinanceProvider(DataProvider):
    name = "yfinance"

    def get_prices(self, tickers, start, end=None) -> pd.DataFrame:
        tickers = list(tickers)
        cached = cache.load("yf_prices", tuple(sorted(tickers)), start, end)
        if cached is not None:
            return cached

        import yfinance as yf

        raw = yf.download(
            tickers,
            start=start,
            end=end,
            auto_adjust=True,      # 'Close' becomes adjusted close
            progress=False,
            group_by="column",
        )
        if raw is None or len(raw) == 0:
            raise RuntimeError("yfinance returned no data; check tickers/dates.")

        # Normalize to a plain dates x tickers frame of adjusted closes.
        if isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"].copy()
        else:  # single ticker
            close = raw[["Close"]].copy()
            close.columns = [tickers[0]]

        close.index = pd.to_datetime(close.index)
        close = self._clean_panel(close)
        cache.save(close, "yf_prices", tuple(sorted(tickers)), start, end)
        return close

    def get_fundamentals(self, tickers) -> pd.DataFrame:
        import yfinance as yf

        rows = {}
        fields = {
            "trailingPE": "pe",
            "priceToBook": "pb",
            "returnOnEquity": "roe",
            "grossMargins": "gross_margin",
            "profitMargins": "net_margin",
            "debtToEquity": "debt_to_equity",
            "marketCap": "market_cap",
            "dividendYield": "dividend_yield",
            "earningsGrowth": "earnings_growth",
        }
        for t in tickers:
            try:
                info = yf.Ticker(t).info
            except Exception:
                info = {}
            rows[t] = {out: info.get(src) for src, out in fields.items()}
        return pd.DataFrame.from_dict(rows, orient="index")
