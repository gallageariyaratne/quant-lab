"""Central configuration for quantlab.

API keys are read from environment variables (load them from a local ``.env``
file via python-dotenv; see ``.env.example``). Nothing here is required to use
the free yfinance data path — keys only unlock the richer FMP fundamentals.
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # optional convenience; not required
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional
    pass

# ---- Paths -----------------------------------------------------------------
PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CACHE_DIR = Path(os.getenv("QUANTLAB_CACHE_DIR", REPO_ROOT / ".cache"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ---- API keys (optional) ---------------------------------------------------
FMP_API_KEY = os.getenv("FMP_API_KEY")  # https://financialmodelingprep.com
ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")

# ---- Defaults --------------------------------------------------------------
TRADING_DAYS = 252
DEFAULT_RISK_FREE = 0.0          # annualized; override per call if you like
DEFAULT_COST_BPS = 10.0          # round-trip-ish transaction cost in basis points
CACHE_TTL_HOURS = 12             # re-fetch prices older than this

__all__ = [
    "PACKAGE_ROOT",
    "REPO_ROOT",
    "CACHE_DIR",
    "FMP_API_KEY",
    "ALPHAVANTAGE_API_KEY",
    "TRADING_DAYS",
    "DEFAULT_RISK_FREE",
    "DEFAULT_COST_BPS",
    "CACHE_TTL_HOURS",
]
