"""Composite provider: the 'mix of both' default.

Prices come from yfinance (free, reliable, global). Fundamentals come from FMP
when a key is configured, otherwise fall back to yfinance's thinner data. This
is what ``get_provider()`` returns unless you ask for something specific.
"""
from __future__ import annotations

import pandas as pd

from ..config import FMP_API_KEY
from .base import DataProvider
from .yfinance_provider import YFinanceProvider


class CompositeProvider(DataProvider):
    name = "composite"

    def __init__(self, price_provider=None, fundamentals_provider=None):
        self.price_provider = price_provider or YFinanceProvider()
        if fundamentals_provider is not None:
            self.fundamentals_provider = fundamentals_provider
        elif FMP_API_KEY:
            from .fmp_provider import FMPProvider

            self.fundamentals_provider = FMPProvider()
        else:
            self.fundamentals_provider = self.price_provider

    def get_prices(self, tickers, start, end=None) -> pd.DataFrame:
        return self.price_provider.get_prices(tickers, start, end)

    def get_fundamentals(self, tickers) -> pd.DataFrame:
        return self.fundamentals_provider.get_fundamentals(tickers)
