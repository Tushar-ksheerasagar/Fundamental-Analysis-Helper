import statistics
from typing import Optional

from ..models.schemas import FundamentalsData, FourLinkagesAnalysis, LinkageResult


def pct(value: Optional[float]) -> str:
    return "N/A" if value is None else f"{value * 100:.1f}%"


def crore(value: Optional[float]) -> str:
    return "N/A" if value is None else f"₹{value / 1e7:,.1f} Cr"


def _result(
    name: str,
    status: str,
    score: Optional[int],
    a_label: str,
    a_value: Optional[float],
    b_label: str,
    b_value: Optional[float],
    insight: str,
    recommendation: str,
) -> LinkageResult:
    return LinkageResult(
        name=name,
        status=status,
        score=score,
        metric_a_label=a_label,
        metric_a_value=a_value,
        metric_b_label=b_label,
        metric_b_value=b_value,
        insight=insight,
        recommendation=recommendation,
    )


def _unavailable(
    name: str,
    a_label: str,
    a_value: Optional[float],
    b_label: str,
    b_value: Optional[float],
    explanation: str,
) -> LinkageResult:
    return _result(
        name,
        "N/A",
        None,
        a_label,
        a_value,
        b_label,
        b_value,
        explanation,
        "No score assigned; obtain comparable, period-aligned financial data.",
    )


def linkage_1(f: FundamentalsData, sector_growth: Optional[float]) -> LinkageResult:
    name = "Industry growth vs company revenue growth"
    company_growth = f.revenue_growth_yoy
    if company_growth is None or sector_growth is None:
        return _unavailable(
            name,
            "Sector peer growth",
            sector_growth,
            "Company annual revenue growth",
            company_growth,
            "Company growth or a sufficiently populated peer estimate is unavailable.",
        )
    difference = company_growth - sector_growth
    if difference >= 0.05:
        status, score = "PASS", 85
        insight = "Company growth is materially above the configured peer median."
    elif difference >= 0:
        status, score = "PASS", 65
        insight = "Company growth is at or slightly above the configured peer median."
    elif difference >= -0.05:
        status, score = "WARN", 40
        insight = "Company growth is slightly below the configured peer median."
    else:
        status, score = "FAIL", 15
        insight = "Company growth materially trails the configured peer median."
    return _result(
        name,
        status,
        score,
        "Sector peer growth",
        sector_growth,
        "Company annual revenue growth",
        company_growth,
        insight,
        "Check whether the difference reflects market-share changes, mix, or cyclicality.",
    )


def linkage_2(f: FundamentalsData) -> LinkageResult:
    name = "Revenue growth vs earnings growth"
    revenue_growth, earnings_growth = f.revenue_growth_yoy, f.earnings_growth_yoy
    if revenue_growth is None or earnings_growth is None:
        return _unavailable(
            name,
            "Annual revenue growth",
            revenue_growth,
            "Annual net-income growth",
            earnings_growth,
            "Both growth rates require comparable annual periods and a positive prior-year base.",
        )
    difference = earnings_growth - revenue_growth
    if earnings_growth > revenue_growth and earnings_growth > 0:
        status, score = "PASS", 85
        insight = "Earnings are growing faster than revenue, consistent with operating leverage."
    elif abs(difference) < 0.03 and earnings_growth > 0:
        status, score = "PASS", 65
        insight = "Earnings growth is broadly in line with revenue growth."
    elif earnings_growth > 0:
        status, score = "WARN", 40
        insight = "Earnings are growing, but slower than revenue."
    else:
        status, score = "FAIL", 15
        insight = "Earnings growth is negative despite the reported revenue trend."
    return _result(
        name,
        status,
        score,
        "Annual revenue growth",
        revenue_growth,
        "Annual net-income growth",
        earnings_growth,
        insight,
        "Review multi-year margins and identify one-off items before drawing a conclusion.",
    )


def linkage_3(
    f: FundamentalsData, sector: Optional[str] = None
) -> LinkageResult:
    name = "Profit after tax vs operating cash flow"
    pat, cfo = f.pat, f.operating_cashflow
    if sector == "Financial Services":
        return _unavailable(
            name, "Annual net income", pat, "Annual operating cash flow", cfo,
            "Cash-flow conversion requires a financial-institution-specific methodology.",
        )
    if pat is None or cfo is None or pat <= 0:
        return _unavailable(
            name,
            "Annual net income",
            pat,
            "Annual operating cash flow",
            cfo,
            "Cash conversion is not scored without positive annual net income and cash-flow data.",
        )
    ratio = cfo / pat
    if ratio >= 1:
        status, score = "PASS", 90
        insight = f"Operating cash flow is at least net income ({ratio:.2f}x conversion)."
    elif ratio >= 0.75:
        status, score = "PASS", 65
        insight = f"Most reported earnings converted to operating cash ({ratio:.2f}x)."
    elif ratio >= 0.5:
        status, score = "WARN", 35
        insight = f"Cash conversion is weak at {ratio:.2f}x; working capital may be absorbing cash."
    else:
        status, score = "FAIL", 10
        insight = f"Cash conversion is materially weak at {ratio:.2f}x."
    return _result(
        name,
        status,
        score,
        "Annual net income",
        pat,
        "Annual operating cash flow",
        cfo,
        insight,
        "Check receivables, inventory, and non-cash earnings adjustments.",
    )


def linkage_4(
    f: FundamentalsData, sector: Optional[str] = None
) -> LinkageResult:
    name = "Operating cash flow vs free cash flow"
    cfo, fcf = f.operating_cashflow, f.free_cashflow
    if sector == "Financial Services":
        return _unavailable(
            name, "Annual operating cash flow", cfo, "Annual free cash flow", fcf,
            "CFO-to-CapEx interpretation is not suitable for financial institutions.",
        )
    if cfo is None or fcf is None:
        return _unavailable(
            name,
            "Annual operating cash flow",
            cfo,
            "Annual free cash flow after CapEx",
            fcf,
            "Cash flow and capital expenditure must be available for the same annual period.",
        )
    if cfo <= 0:
        status, score = "FAIL", 10
        insight = "Operating cash flow is non-positive; an FCF/CFO ratio is not meaningful."
    else:
        ratio = fcf / cfo
        if ratio >= 0.75:
            status, score = "PASS", 90
            insight = f"Free cash flow is {ratio:.0%} of operating cash flow."
        elif ratio >= 0.5:
            status, score = "PASS", 65
            insight = f"Free cash flow is {ratio:.0%} of operating cash flow."
        elif ratio >= 0.25:
            status, score = "WARN", 35
            insight = f"CapEx leaves only {ratio:.0%} of operating cash flow as free cash flow."
        else:
            status, score = "FAIL", 10
            insight = f"CapEx leaves only {ratio:.0%} of operating cash flow as free cash flow."
    return _result(
        name,
        status,
        score,
        "Annual operating cash flow",
        cfo,
        "Annual free cash flow after CapEx",
        fcf,
        insight,
        "Assess whether CapEx is temporary growth investment or recurring maintenance spend.",
    )


def linkage_5_roic(
    f: FundamentalsData, sector: Optional[str] = None
) -> LinkageResult:
    name = "Return on invested capital"
    roic = f.roic
    if sector == "Financial Services":
        return _unavailable(
            name, "ROIC", roic, "Sector-specific return metric", None,
            "Financial institutions need sector-specific capital and return measures.",
        )
    if roic is None:
        return _unavailable(
            name, "ROIC", None, "Indicative hurdle", 0.10,
            "ROIC could not be calculated from annual operating income, taxes, and balance sheets.",
        )
    if roic >= 0.15:
        status, score = "PASS", 85
    elif roic >= 0.10:
        status, score = "PASS", 65
    elif roic >= 0.05:
        status, score = "WARN", 40
    else:
        status, score = "FAIL", 15
    return _result(
        name,
        status,
        score,
        "Calculated ROIC",
        roic,
        "Illustrative 10% reference (not company WACC)",
        0.10,
        "ROIC is an approximate return on operating capital using reported annual statements.",
        "Compare with a company- and currency-specific cost of capital; this reference is not WACC.",
    )


def linkage_6_incremental_roic(
    f: FundamentalsData, sector: Optional[str] = None
) -> LinkageResult:
    name = "Revenue growth vs return on incremental capital"
    incremental_roic = f.incremental_roic
    if sector == "Financial Services":
        return _unavailable(
            name, "Annual revenue growth", f.revenue_growth_yoy,
            "Incremental ROIC", incremental_roic,
            "Incremental invested-capital analysis is not tailored for financial institutions.",
        )
    if f.revenue_growth_yoy is None or incremental_roic is None:
        return _unavailable(
            name,
            "Annual revenue growth",
            f.revenue_growth_yoy,
            "Incremental ROIC",
            incremental_roic,
            "Requires two comparable years of revenue, tax, operating income, and invested capital.",
        )
    if incremental_roic >= 0.15 and f.revenue_growth_yoy > 0:
        status, score = "PASS", 85
    elif incremental_roic >= 0.10:
        status, score = "PASS", 65
    elif incremental_roic > 0:
        status, score = "WARN", 40
    else:
        status, score = "FAIL", 15
    return _result(
        name,
        status,
        score,
        "Annual revenue growth",
        f.revenue_growth_yoy,
        "Incremental ROIC",
        incremental_roic,
        "Compares recent sales growth with returns generated on additional invested capital.",
        "Treat this as a short-period signal; acquisitions and one-off investment can distort it.",
    )


def linkage_7_debt_service(
    f: FundamentalsData, sector: Optional[str]
) -> LinkageResult:
    name = "Debt burden vs debt-service capacity"
    if sector == "Financial Services":
        return _unavailable(
            name, "Net debt / EBITDA", None, "Interest coverage", None,
            "Industrial-company leverage ratios are not suitable for financial institutions.",
        )
    net_debt = f.net_debt_to_ebitda
    coverage = f.interest_coverage
    if net_debt is None and coverage is None:
        return _unavailable(
            name, "Net debt / EBITDA", None, "Interest coverage", None,
            "Debt and interest-coverage data are unavailable.",
        )
    scores: list[int] = []
    if net_debt is not None:
        scores.append(85 if net_debt <= 2 else 55 if net_debt <= 4 else 15)
    if coverage is not None:
        scores.append(85 if coverage >= 5 else 50 if coverage >= 2 else 15)
    score = int(statistics.mean(scores))
    status = "PASS" if score >= 65 else "WARN" if score >= 35 else "FAIL"
    return _result(
        name,
        status,
        score,
        "Net debt / EBITDA",
        net_debt,
        "Interest coverage",
        coverage,
        "Uses available leverage and interest-coverage indicators; missing components are not imputed.",
        "Review debt maturities, lease obligations, and sector-specific leverage norms.",
    )


def linkage_8_margin_trend(f: FundamentalsData) -> LinkageResult:
    name = "Operating margin trend"
    change = f.operating_margin_change
    if change is None:
        return _unavailable(
            name, "Change in annual operating margin", None, "Reference", 0.0,
            "Two comparable annual revenue and operating-income observations are required.",
        )
    if change >= 0.02:
        status, score = "PASS", 85
    elif change >= 0:
        status, score = "PASS", 65
    elif change >= -0.02:
        status, score = "WARN", 40
    else:
        status, score = "FAIL", 15
    return _result(
        name,
        status,
        score,
        "Year-over-year operating-margin change",
        change,
        "No change",
        0.0,
        "Tracks the change in operating margin across the two latest annual periods.",
        "Investigate input costs, pricing, product mix, and exceptional expenses.",
    )


def linkage_9_dilution(f: FundamentalsData) -> LinkageResult:
    name = "Earnings growth vs share dilution"
    dilution = f.diluted_share_growth
    if dilution is None:
        return _unavailable(
            name, "Diluted average share growth", None, "Reference", 0.02,
            "Comparable diluted-share counts are unavailable for the latest two annual periods.",
        )
    if dilution <= 0.01:
        status, score = "PASS", 80
    elif dilution <= 0.03:
        status, score = "WARN", 50
    else:
        status, score = "FAIL", 20
    return _result(
        name,
        status,
        score,
        "Annual diluted-share growth",
        dilution,
        "Illustrative 2% reference",
        0.02,
        "Share-count growth can dilute per-share ownership even when total earnings rise.",
        "Check stock-based compensation, equity issuance, buybacks, and per-share earnings.",
    )


def linkage_10_working_capital(
    f: FundamentalsData, sector: Optional[str] = None
) -> LinkageResult:
    name = "Growth vs working-capital intensity"
    change = f.working_capital_intensity_change
    if sector == "Financial Services":
        return _unavailable(
            name, "Working-capital intensity change", change, "Sector-specific measure", None,
            "Operating working-capital ratios are not suitable for financial institutions.",
        )
    if change is None:
        return _unavailable(
            name, "Change in operating working capital / revenue", None, "Reference", 0.0,
            "Comparable receivables, inventory, payables, and revenue data are required.",
        )
    if change <= 0:
        status, score = "PASS", 80
    elif change <= 0.02:
        status, score = "PASS", 65
    elif change <= 0.05:
        status, score = "WARN", 40
    else:
        status, score = "FAIL", 15
    return _result(
        name,
        status,
        score,
        "Change in operating working capital / revenue",
        change,
        "No increase",
        0.0,
        "A rising working-capital share of revenue may indicate cash being tied up in operations.",
        "Review receivable days, inventory turns, and payable days over several years.",
    )


def build_four_linkages(
    fundamentals: FundamentalsData,
    sector_growth: Optional[float] = None,
    sector: Optional[str] = None,
) -> FourLinkagesAnalysis:
    core = (
        linkage_1(fundamentals, sector_growth),
        linkage_2(fundamentals),
        linkage_3(fundamentals, sector),
        linkage_4(fundamentals, sector),
    )
    additional = (
        linkage_5_roic(fundamentals, sector),
        linkage_6_incremental_roic(fundamentals, sector),
        linkage_7_debt_service(fundamentals, sector),
        linkage_8_margin_trend(fundamentals),
        linkage_9_dilution(fundamentals),
        linkage_10_working_capital(fundamentals, sector),
    )
    results = core + additional
    scores = [result.score for result in results if result.score is not None]
    score_families = (
        core,
        additional[:2],
        additional[2:3],
        (additional[3], additional[5]),
        additional[4:5],
    )
    family_scores = [
        statistics.mean(
            result.score for result in family if result.score is not None
        )
        for family in score_families
        if any(result.score is not None for result in family)
    ]
    overall = int(round(statistics.mean(family_scores))) if family_scores else 50
    coverage = round(100 * len(scores) / len(results))
    summary = (
        f"{len(scores)} of {len(results)} signals across {len(family_scores)} families contributed "
        "to the business-quality score. Available families are equally weighted; "
        "the score is not calibrated against historical returns."
    )
    if sector == "Financial Services":
        summary += " A financial-institution-specific framework is needed for a reliable result."
    return FourLinkagesAnalysis(
        overall_score=overall,
        linkage_1=core[0],
        linkage_2=core[1],
        linkage_3=core[2],
        linkage_4=core[3],
        additional_linkages=list(additional),
        data_coverage_pct=coverage,
        summary=summary,
    )
