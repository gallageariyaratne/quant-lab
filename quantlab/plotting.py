"""Matplotlib helpers. Imports of matplotlib are local so the rest of the
package works in headless/CI contexts without a display backend.
"""
from __future__ import annotations

import pandas as pd

from . import metrics


def plot_equity(result, ax=None, log: bool = True):
    """Equity curve vs benchmark with a drawdown panel underneath."""
    import matplotlib.pyplot as plt

    if ax is None:
        fig, (ax, ax2) = plt.subplots(
            2, 1, figsize=(11, 6), height_ratios=[3, 1], sharex=True
        )
    else:
        fig, ax2 = ax.figure, None

    ax.plot(result.equity.index, result.equity.values, label="Strategy", lw=1.6)
    if result.benchmark is not None:
        ax.plot(
            result.benchmark.index,
            result.benchmark.values,
            label="Benchmark",
            lw=1.2,
            alpha=0.8,
        )
    if log:
        ax.set_yscale("log")
    ax.set_ylabel("Growth of 1 (log)" if log else "Growth of 1")
    ax.legend(loc="upper left")
    ax.set_title("Backtest equity curve")
    ax.grid(alpha=0.3)

    if ax2 is not None:
        dd = metrics.drawdown_series(result.returns)
        ax2.fill_between(dd.index, dd.values, 0, color="crimson", alpha=0.35)
        ax2.set_ylabel("Drawdown")
        ax2.grid(alpha=0.3)
        fig.tight_layout()
    return fig


def plot_weights(result, ax=None, top: int = 12):
    """Stacked area of portfolio weights over time (top contributors)."""
    import matplotlib.pyplot as plt

    w = result.weights
    if w.empty:
        raise ValueError("No weight history to plot.")
    keep = w.mean().sort_values(ascending=False).head(top).index
    plot_df = w[keep]
    if ax is None:
        fig, ax = plt.subplots(figsize=(11, 4))
    ax.stackplot(plot_df.index, plot_df.T.values, labels=list(keep))
    ax.set_ylabel("Weight")
    ax.set_title(f"Portfolio weights (top {top})")
    ax.legend(loc="upper left", ncol=4, fontsize=8)
    ax.grid(alpha=0.3)
    return ax.figure
