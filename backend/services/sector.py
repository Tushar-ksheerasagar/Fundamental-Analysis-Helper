import math
import statistics
from typing import Optional

import yfinance as yf


SECTOR_PEERS = {
    "Technology": {
        "IN": ("TCS.NS", "INFY.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS"),
        "US": ("AAPL", "MSFT", "NVDA", "ORCL", "ADBE"),
    },
    "Financial Services": {
        "IN": ("HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS"),
        "US": ("JPM", "BAC", "GS", "MS", "WFC"),
    },
    "Healthcare": {
        "IN": ("SUNPHARMA.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS", "APOLLOHOSP.NS"),
        "US": ("LLY", "JNJ", "MRK", "ABBV", "PFE"),
    },
    "Consumer Cyclical": {
        "IN": ("MARUTI.NS", "TATAMOTORS.NS", "M&M.NS", "TITAN.NS", "BAJAJ-AUTO.NS"),
        "US": ("AMZN", "TSLA", "HD", "NKE", "MCD"),
    },
    "Consumer Defensive": {
        "IN": ("HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "DABUR.NS"),
        "US": ("WMT", "PG", "KO", "PEP", "COST"),
    },
    "Industrials": {
        "IN": ("LT.NS", "SIEMENS.NS", "ABB.NS", "BEL.NS", "HAL.NS"),
        "US": ("CAT", "GE", "HON", "UPS", "RTX"),
    },
    "Energy": {
        "IN": ("RELIANCE.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "COALINDIA.NS"),
        "US": ("XOM", "CVX", "COP", "SLB", "EOG"),
    },
    "Basic Materials": {
        "IN": ("TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ULTRACEMCO.NS", "GRASIM.NS"),
        "US": ("LIN", "SHW", "FCX", "NEM", "NUE"),
    },
}


def _market_for_ticker(ticker: str) -> str:
    return "IN" if ticker.upper().endswith((".NS", ".BO")) else "US"


def _peer_revenue_growth(symbol: str) -> Optional[float]:
    try:
        value = yf.Ticker(symbol).info.get("revenueGrowth")
        growth = float(value) if value is not None else None
        return growth if growth is not None and math.isfinite(growth) else None
    except (TypeError, ValueError, AttributeError):
        return None


def get_live_sector_growth(
    sector: str, ticker: str
) -> Optional[float]:
    """Estimate sector growth from current yfinance peer revenue growth values."""
    peers_by_market = SECTOR_PEERS.get(sector)
    if not peers_by_market:
        return None

    normalized_ticker = ticker.upper()
    peer_symbols = tuple(
        symbol
        for symbol in peers_by_market[_market_for_ticker(ticker)]
        if symbol.upper() != normalized_ticker
    )
    growth_values = [
        growth
        for symbol in peer_symbols
        if (growth := _peer_revenue_growth(symbol)) is not None
    ]
    if len(growth_values) < 2:
        return None
    return statistics.median(growth_values)
