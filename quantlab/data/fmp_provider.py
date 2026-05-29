"""Financial Modeling Prep provider (needs FMP_API_KEY).

FMP gives cleaner, more complete fundamentals than Yahoo's ``.info`` blob, so
in the composite setup we prefer FMP for fundamentals when a key is available.
Free FMP tier is rate-limited and US-only; the code degrades gracefully.
"""
from __future__ import annotations

from typing import Iterable

import pandas as pd

from ..config import FMP_API_KEY
from . import cache
from .base import DataProvider

BASE = "https://financialmodelingprep.com/api/v3"


class FMPProvider(DataProvider):
    name = "fmp"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or FMP_API_KEY
        if not self.api_key:
            raise RuntimeError(
                "No FMP API key. Set FMP_API_KEY in your environment/.env, "
                "or use the yfinance provider instead."
            )

    def _get(self, path: str, **params):
        import requests

        params["apikey"] = self.api_key
        r = requests.get(f"{BASE}/{path}", params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def get_prices(self, tickers, start, end=None) -> pd.DataFrame:
        tickers = list(tickers)
        cached = cache.load("fmp_prices", tuple(sorted(tickers)), start, end)
        if cached is not None:
            return cached

        series = {}
        for t in tickers:
            data = self._get(
                f"historical-price-full/{t}",
                **{"from": start, **({"to": end} if end else {})},
            )
            hist = data.get("historical", []) if isinstance(data, dict) else []
            if not hist:
                continue
            s = pd.Series(
                {row["date"]: row.get("adjClose", row.get("close")) for row in hist}
            )
            s.index = pd.to_datetime(s.index)
            series[t] = s.sort_index()

        if not series:
            raise RuntimeError("FMP returned no price data for the given tickers.")
        panel = self._clean_panel(pd.DataFrame(series))
        cache.save(panel, "fmp_prices", tuple(sorted(tickers)), start, end)
        return panel

    def get_fundamentals(self, tickers) -> pd.DataFrame:
        rows = {}
        for t in tickers:
            try:
                ratios = self._get(f"ratios-ttm/{t}")
                prof = self._get(f"profile/{t}")
            except Exception:
                ratios, prof = [], []
            r = ratios[0] if ratios else {}
            p = prof[0] if prof else {}
            rows[t] = {
                "pe": r.get("peRatioTTM"),
                "pb": r.get("priceToBookRatioTTM"),
                "roe": r.get("returnOnEquityTTM"),
                "gross_margin": r.get("grossProfitMarginTTM"),
                "net_margin": r.get("netProfitMarginTTM"),
                "debt_to_equity": r.get("debtEquityRatioTTM"),
                "current_ratio": r.get("currentRatioTTM"),
                "dividend_yield": r.get("dividendYieldTTM"),
                "market_cap": p.get("mktCap"),
                "sector": p.get("sector"),
                "industry": p.get("industry"),
            }
        return pd.DataFrame.from_dict(rows, orient="index")
