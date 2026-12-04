from typing import Any, Optional

import pandas as pd

from ..models.schemas import CompanyProfile, FundamentalsData
from .fetcher import safe_get


def _statement_periods(statement: Any, count: int = 3) -> list[str]:
    try:
        return [str(pd.Timestamp(column).date()) for column in statement.columns[:count]]
    except (AttributeError, TypeError, ValueError):
        return []


def _statement_map(
    statement: Any, row_names: tuple[str, ...], count: int = 3
) -> dict[str, Optional[float]]:
    periods = _statement_periods(statement, count)
    if not periods:
        return {}
    try:
        for row_name in row_names:
            if row_name not in statement.index:
                continue
            row = statement.loc[row_name]
            return {
                period: float(value) if pd.notna(value) else None
                for period, value in zip(periods, row.iloc[:count])
            }
    except (AttributeError, IndexError, TypeError, ValueError, KeyError):
        return {}
    return {}


def _first_common_period(
    periods: list[str], *series: dict[str, Optional[float]]
) -> Optional[str]:
    for period in periods:
        if all(period in values and values[period] is not None for values in series):
            return period
    return None


def _previous_annual_period(periods: list[str], period: str) -> Optional[str]:
    try:
        current_index = periods.index(period)
        previous = periods[current_index + 1]
        days_apart = (pd.Timestamp(period) - pd.Timestamp(previous)).days
    except (IndexError, TypeError, ValueError):
        return None
    return previous if 330 <= days_apart <= 400 else None


def _growth_at_period(
    values: dict[str, Optional[float]], periods: list[str], period: str
) -> Optional[float]:
    previous_period = _previous_annual_period(periods, period)
    if previous_period is None:
        return None
    current = values.get(period)
    previous = values.get(previous_period)
    if current is None or previous is None or previous <= 0:
        return None
    return current / previous - 1


def _capital_map(balance_sheet: Any) -> dict[str, Optional[float]]:
    debt = _statement_map(balance_sheet, ("Total Debt",))
    if not debt:
        long_term = _statement_map(
            balance_sheet,
            ("Long Term Debt", "Long Term Debt And Capital Lease Obligation"),
        )
        current = _statement_map(
            balance_sheet,
            ("Current Debt", "Current Debt And Capital Lease Obligation"),
        )
        debt = {
            period: long_term[period] + current[period]
            if long_term.get(period) is not None and current.get(period) is not None
            else None
            for period in long_term.keys() & current.keys()
        }

    equity = _statement_map(
        balance_sheet,
        (
            "Stockholders Equity",
            "Total Stockholder Equity",
            "Stockholders Equity Including Minority Interest",
            "Common Stock Equity",
        ),
    )
    cash = _statement_map(
        balance_sheet,
        ("Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"),
    )
    return {
        period: debt[period] + equity[period] - cash[period]
        if debt.get(period) is not None
        and equity.get(period) is not None
        and cash.get(period) is not None
        else None
        for period in debt.keys() & equity.keys() & cash.keys()
    }


def _nopat(
    operating_income: Optional[float],
    tax_provision: Optional[float],
    pretax_income: Optional[float],
) -> Optional[float]:
    if (
        operating_income is None
        or tax_provision is None
        or pretax_income is None
        or pretax_income <= 0
        or tax_provision < 0
        or tax_provision / pretax_income > 0.5
    ):
        return None
    return operating_income * (1 - tax_provision / pretax_income)


def _working_capital_intensity_change(
    balance_sheet: Any,
    revenue: dict[str, Optional[float]],
    periods: list[str],
    latest_period: str,
) -> Optional[float]:
    receivables = _statement_map(
        balance_sheet, ("Accounts Receivable", "Receivables")
    )
    inventory = _statement_map(balance_sheet, ("Inventory",))
    payables = _statement_map(
        balance_sheet, ("Accounts Payable", "Payables And Accrued Expenses")
    )
    previous_period = _previous_annual_period(periods, latest_period)
    if previous_period is None:
        return None

    intensities: list[float] = []
    for period in (latest_period, previous_period):
        period_revenue = revenue.get(period)
        components = (
            receivables.get(period),
            inventory.get(period),
            payables.get(period),
        )
        if (
            period_revenue is None
            or period_revenue <= 0
            or any(value is None for value in components)
        ):
            return None
        receivable, stock, payable = components
        intensities.append((receivable + stock - payable) / period_revenue)
    return intensities[0] - intensities[1]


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
    balance_sheet = raw.get("balance_sheet")
    periods = _statement_periods(financials)

    revenue = _statement_map(financials, ("Total Revenue", "Operating Revenue"))
    net_income = _statement_map(
        financials, ("Net Income", "Net Income Common Stockholders")
    )
    operating_income = _statement_map(
        financials, ("Operating Income", "Operating Income Loss")
    )
    tax_provision = _statement_map(financials, ("Tax Provision",))
    pretax_income = _statement_map(
        financials, ("Pretax Income", "Income Before Tax")
    )
    cfo = _statement_map(
        cashflow,
        ("Operating Cash Flow", "Total Cash From Operating Activities"),
        3,
    )
    capex = _statement_map(
        cashflow, ("Capital Expenditure", "Capital Expenditures"), 3
    )
    diluted_shares = _statement_map(
        financials, ("Diluted Average Shares", "Basic Average Shares")
    )
    interest_expense = _statement_map(
        financials, ("Interest Expense", "Interest Expense Non Operating")
    )
    capital = _capital_map(balance_sheet)

    latest_period = _first_common_period(
        periods, revenue, net_income, cfo, capex
    ) or _first_common_period(periods, revenue, net_income)
    if latest_period is None:
        latest_period = periods[0] if periods else ""

    previous_period = _previous_annual_period(periods, latest_period)

    latest_pat = net_income.get(latest_period)
    latest_cfo = cfo.get(latest_period)
    latest_capex = capex.get(latest_period)
    if latest_capex is not None:
        latest_capex = abs(latest_capex)
    free_cashflow = (
        latest_cfo - latest_capex
        if latest_cfo is not None and latest_capex is not None
        else None
    )

    roic: Optional[float] = None
    incremental_roic: Optional[float] = None
    if previous_period is not None:
        current_nopat = _nopat(
            operating_income.get(latest_period),
            tax_provision.get(latest_period),
            pretax_income.get(latest_period),
        )
        previous_nopat = _nopat(
            operating_income.get(previous_period),
            tax_provision.get(previous_period),
            pretax_income.get(previous_period),
        )
        current_capital = capital.get(latest_period)
        previous_capital = capital.get(previous_period)
        if (
            current_nopat is not None
            and current_capital is not None
            and previous_capital is not None
        ):
            average_capital = (current_capital + previous_capital) / 2
            if average_capital > 0:
                roic = current_nopat / average_capital
        if (
            current_nopat is not None
            and previous_nopat is not None
            and current_capital is not None
            and previous_capital is not None
            and current_capital > previous_capital
        ):
            incremental_roic = (current_nopat - previous_nopat) / (
                current_capital - previous_capital
            )

    operating_margin_change: Optional[float] = None
    if previous_period is not None:
        current_revenue = revenue.get(latest_period)
        previous_revenue = revenue.get(previous_period)
        current_operating_income = operating_income.get(latest_period)
        previous_operating_income = operating_income.get(previous_period)
        if (
            current_revenue is not None
            and previous_revenue is not None
            and current_revenue > 0
            and previous_revenue > 0
            and current_operating_income is not None
            and previous_operating_income is not None
        ):
            operating_margin_change = (
                current_operating_income / current_revenue
                - previous_operating_income / previous_revenue
            )

    debt = safe_get(info, "totalDebt")
    cash = safe_get(info, "totalCash")
    ebitda = safe_get(info, "ebitda")
    net_debt_to_ebitda = (
        (debt - cash) / ebitda
        if debt is not None and cash is not None and ebitda is not None and ebitda > 0
        else None
    )
    latest_operating_income = operating_income.get(latest_period)
    latest_interest = interest_expense.get(latest_period)
    interest_coverage = (
        latest_operating_income / abs(latest_interest)
        if latest_operating_income is not None
        and latest_interest is not None
        and latest_interest != 0
        else None
    )

    return FundamentalsData(
        financial_period=latest_period or None,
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
        revenue_growth_yoy=_growth_at_period(revenue, periods, latest_period),
        earnings_growth_yoy=_growth_at_period(net_income, periods, latest_period),
        debt_to_equity=safe_get(info, "debtToEquity"),
        current_ratio=safe_get(info, "currentRatio"),
        quick_ratio=safe_get(info, "quickRatio"),
        operating_cashflow=latest_cfo,
        free_cashflow=free_cashflow,
        capex=latest_capex,
        pat=latest_pat,
        revenue_ttm=safe_get(info, "totalRevenue"),
        earnings_ttm=safe_get(info, "netIncomeToCommon"),
        roic=roic,
        incremental_roic=incremental_roic,
        net_debt_to_ebitda=net_debt_to_ebitda,
        interest_coverage=interest_coverage,
        operating_margin_change=operating_margin_change,
        diluted_share_growth=_growth_at_period(
            diluted_shares, periods, latest_period
        ),
        working_capital_intensity_change=_working_capital_intensity_change(
            balance_sheet, revenue, periods, latest_period
        )
        if latest_period
        else None,
    )
