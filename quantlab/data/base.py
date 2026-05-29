"""Provider interface. Concrete providers return data in one canonical shape.

Canonical shapes
----------------
prices       : DataFrame, index = DatetimeIndex (daily), columns = tickers,
               values = adjusted close (split/dividend adjusted).
fundamentals : DataFrame, index = tickers, columns = metric names
               (e.g. pe, pb, roe, gross_margin, market_cap, ...).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable

import pandas as pd


class DataProvider(ABC):
    name: str = "base"

    @abstractmethod
    def get_prices(
        self,
        tickers: Iterable[str],
        start: str,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Return an adjusted-close price panel (dates x tickers)."""

    def get_fundamentals(self, tickers: Iterable[str]) -> pd.DataFrame:
        """Return a current-snapshot fundamentals table (tickers x metrics).

        Optional: providers without fundamentals may raise NotImplementedError.
        """
        raise NotImplementedError(
            f"{self.name} provider does not implement fundamentals"
        )

    @staticmethod
    def _clean_panel(df: pd.DataFrame) -> pd.DataFrame:
        df = df.sort_index()
        df = df[~df.index.duplicated(keep="last")]
        # drop columns that are entirely empty
        df = df.dropna(axis=1, how="all")
        return df
