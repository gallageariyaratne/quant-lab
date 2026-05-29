"""Cross-sectional screener — 'what passes my screen right now'.

This works on a *current snapshot* of fundamentals/factors. It is deliberately
separate from the backtester: screening live fundamentals and then backtesting
them naively invites look-ahead and survivorship bias, because point-in-time
historical fundamentals are hard to get right on free data. Use this to build
and inspect today's candidate list; use price-based strategies for backtests.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

from . import factors


@dataclass
class Screen:
    """A composable screen: hard filters + a soft ranking composite.

    Example
    -------
    >>> s = (Screen()
    ...      .filter("pe", "<", 25)
    ...      .filter("roe", ">", 0.15)
    ...      .rank({"roe": 1.0, "gross_margin": 0.5, "pe": 0.5},
    ...            higher_is_better={"pe": False}))
    >>> result = s.run(fundamentals_df)
    """

    filters: list[tuple[str, str, float]] = field(default_factory=list)
    rank_weights: dict[str, float] | None = None
    rank_higher_is_better: dict[str, bool] | None = None

    _OPS: dict[str, Callable[[pd.Series, float], pd.Series]] = field(
        default_factory=lambda: {
            "<": lambda s, v: s < v,
            "<=": lambda s, v: s <= v,
            ">": lambda s, v: s > v,
            ">=": lambda s, v: s >= v,
            "==": lambda s, v: s == v,
            "!=": lambda s, v: s != v,
        },
        repr=False,
    )

    def filter(self, column: str, op: str, value: float) -> "Screen":
        if op not in self._OPS:
            raise ValueError(f"Unsupported operator {op!r}")
        self.filters.append((column, op, value))
        return self

    def rank(self, weights: dict[str, float], higher_is_better=None) -> "Screen":
        self.rank_weights = weights
        self.rank_higher_is_better = higher_is_better or {}
        return self

    def run(self, data: pd.DataFrame, top: int | None = None) -> pd.DataFrame:
        """Apply filters, rank, and return the sorted candidate table."""
        df = data.copy()
        mask = pd.Series(True, index=df.index)
        for col, op, val in self.filters:
            if col not in df.columns:
                continue
            col_mask = self._OPS[op](pd.to_numeric(df[col], errors="coerce"), val)
            mask &= col_mask.fillna(False)
        df = df[mask]

        if self.rank_weights:
            df = df.assign(
                score=factors.composite(
                    df, self.rank_weights, self.rank_higher_is_better
                )
            ).sort_values("score", ascending=False)

        return df.head(top) if top else df
