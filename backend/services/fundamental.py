from typing import Any, Optional

import pandas as pd

from ..models.schemas import CompanyProfile, FundamentalsData
from .fetcher import safe_get


def _extract_statement_value(
    statement: Any, row_names: tuple[str, ...], col_index: int = 0
) -> Optional[float]:
    if statement is None:
        return None
    try:
        for row_name in row_names:
            if row_name in statement.index:
                value = statement.loc[row_name].iloc[col_index]
                return float(value) if pd.notna(value) else None
    except (IndexError, TypeError, ValueError, KeyError):
        return None
    return None


def extract_income_stmt_value(
    financials: Any, row_name: str, col_index: int = 0
) -> Optional[float]:
    return _extract_statement_value(financials, (row_name,), col_index)


def extract_cashflow_value(
    cashflow: Any, row_name: str, col_index: int = 0
) -> Optional[float]:
    return _extract_statement_value(cashflow, (row_name,), col_index)


def build_profile(info: dict[str, Any], ticker: str) -> CompanyProfile:
    return CompanyProfile(
        ticker=ticker.upper(),
        name=info.get("longName") or info.get("shortName") or ticker.upper(),
        sector=info.get("sector") or "N/A",
        industry=info.get("industry") or "N/A",
        country=info.get("country") or "N/A",
        market_cap=safe_get(info, "marketCap"),
        description=info.get("longBusinessSummary"),
        website=info.get("website"),
        employees=info.get("fullTimeEmployees"),
        exchange=info.get("exchange"),
    )


def build_fundamentals(raw: dict[str, Any]) -> FundamentalsData:
    info = raw.get("info", {})
    financials = raw.get("financials")
    cashflow = raw.get("cashflow")

    cfo = _extract_statement_value(
        cashflow, ("Operating Cash Flow", "Total Cash From Operating Activities")
    )
    capex = _extract_statement_value(
        cashflow, ("Capital Expenditure", "Capital Expenditures")
    )
    if capex is not None:
        capex = abs(capex)

    free_cashflow = safe_get(info, "freeCashflow")
    if free_cashflow is None and cfo is not None and capex is not None:
        free_cashflow = cfo - capex

    pat = _extract_statement_value(financials, ("Net Income",))
    if pat is None:
        pat = safe_get(info, "netIncomeToCommon")
    revenue = _extract_statement_value(financials, ("Total Revenue",))
    if revenue is None:
        revenue = safe_get(info, "totalRevenue")

    return FundamentalsData(
        pe_ratio=safe_get(info, "trailingPE"),
        pb_ratio=safe_get(info, "priceToBook"),
        ps_ratio=safe_get(info, "priceToSalesTrailing12Months"),
        ev_ebitda=safe_get(info, "enterpriseToEbitda"),
        peg_ratio=safe_get(info, "pegRatio"),
        gross_margin=safe_get(info, "grossMargins"),
        operating_margin=safe_get(info, "operatingMargins"),
        net_margin=safe_get(info, "profitMargins"),
        roe=safe_get(info, "returnOnEquity"),
        roa=safe_get(info, "returnOnAssets"),
        revenue_growth_yoy=safe_get(info, "revenueGrowth"),
        earnings_growth_yoy=safe_get(info, "earningsGrowth"),
        debt_to_equity=safe_get(info, "debtToEquity"),
        current_ratio=safe_get(info, "currentRatio"),
        quick_ratio=safe_get(info, "quickRatio"),
        operating_cashflow=cfo,
        free_cashflow=free_cashflow,
        capex=capex,
        pat=pat,
        revenue_ttm=revenue,
        earnings_ttm=pat,
    )
