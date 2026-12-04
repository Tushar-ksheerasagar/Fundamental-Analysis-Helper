from typing import Any, Optional

import yfinance as yf


def fetch_ticker_data(ticker: str) -> dict[str, Any]:
    """Fetch the raw company and financial statement data used by the analyzer."""
    ticker_obj = yf.Ticker(ticker)
    info = ticker_obj.info or {}

    statements: dict[str, Any] = {}
    for key, attribute in (
        ("financials", "financials"),
        ("cashflow", "cashflow"),
        ("balance_sheet", "balance_sheet"),
        ("quarterly_financials", "quarterly_financials"),
    ):
        try:
            statements[key] = getattr(ticker_obj, attribute)
        except Exception:
            statements[key] = None

    return {"info": info, **statements, "ticker_obj": ticker_obj}


def _has_company_info(raw: dict[str, Any]) -> bool:
    info = raw.get("info", {})
    return bool(info and info.get("symbol"))


def resolve_ticker(query: str) -> tuple[str, dict[str, Any]]:
    """Resolve a ticker symbol or company name to the best Yahoo Finance symbol."""
    normalized = query.strip().upper()
    candidates = [normalized]
    if "." not in normalized and " " not in normalized:
        candidates = [f"{normalized}.NS", normalized, f"{normalized}.BO"]

    for candidate in candidates:
        raw = fetch_ticker_data(candidate)
        if _has_company_info(raw):
            return candidate, raw

    try:
        search = yf.Search(query.strip(), max_results=10)
        quotes = search.quotes or []
    except Exception:
        quotes = []

    ranked_quotes = sorted(
        quotes,
        key=lambda quote: (
            0 if quote.get("exchange") == "NSI" else 1,
            0 if quote.get("quoteType") == "EQUITY" else 1,
        ),
    )
    for quote in ranked_quotes:
        symbol = quote.get("symbol")
        if not symbol:
            continue
        raw = fetch_ticker_data(symbol)
        if _has_company_info(raw):
            return symbol, raw

    raise LookupError(f"Could not find a listed stock matching '{query.strip()}'.")


def search_ticker_suggestions(query: str, limit: int = 8) -> list[dict[str, str]]:
    """Return equity search results suitable for autocomplete."""
    search = yf.Search(query.strip(), max_results=limit)
    quotes = search.quotes or []
    suggestions: list[dict[str, str]] = []
    for quote in quotes:
        if quote.get("quoteType") not in (None, "EQUITY"):
            continue
        symbol = quote.get("symbol")
        name = quote.get("longname") or quote.get("shortname")
        if not symbol or not name:
            continue
        suggestions.append({
            "symbol": str(symbol),
            "name": str(name),
            "exchange": str(quote.get("exchange") or ""),
        })
    return suggestions


def safe_get(info: dict[str, Any], key: str) -> Optional[float]:
    value = info.get(key)
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number != float("inf") and number != float("-inf") else None
