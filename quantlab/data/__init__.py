"""Data access layer.

Quick start::

    from quantlab.data import get_provider
    prices = get_provider().get_prices(["AAPL", "MSFT"], start="2018-01-01")
"""
from __future__ import annotations

from .base import DataProvider
from .composite_provider import CompositeProvider
from .yfinance_provider import YFinanceProvider


def get_provider(kind: str = "auto") -> DataProvider:
    """Return a data provider.

    Parameters
    ----------
    kind : {"auto", "composite", "yfinance", "fmp"}
        ``auto``/``composite`` -> yfinance prices + FMP fundamentals if a key
        is set (the recommended mix). ``yfinance`` -> free only. ``fmp`` ->
        FMP for everything (requires FMP_API_KEY).
    """
    kind = kind.lower()
    if kind in ("auto", "composite"):
        return CompositeProvider()
    if kind in ("yf", "yfinance"):
        return YFinanceProvider()
    if kind == "fmp":
        from .fmp_provider import FMPProvider

        return FMPProvider()
    raise ValueError(f"Unknown provider kind: {kind!r}")


__all__ = ["DataProvider", "CompositeProvider", "YFinanceProvider", "get_provider"]
