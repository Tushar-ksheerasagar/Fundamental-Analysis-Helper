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
    score: int,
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


def linkage_1(f: FundamentalsData, sector_growth: Optional[float]) -> LinkageResult:
    name = "Linkage 1: Industry Growth vs Company Growth"
    company_growth = f.revenue_growth_yoy
    if company_growth is None:
        return _result(
            name, "N/A", 50, "Sector Growth (est.)", sector_growth,
            "Company Revenue Growth", None,
            "Revenue growth data unavailable for this ticker.",
            "Check the company's annual report for revenue trend.",
        )
    sector_estimate = sector_growth if sector_growth is not None else 0.10
    difference = company_growth - sector_estimate
    if difference >= 0.05:
        status, score = "PASS", 85
        insight = f"Company is growing at {pct(company_growth)}, outpacing estimated sector growth of {pct(sector_estimate)} by {pct(difference)}. This signals market share gain."
        recommendation = "Positive. Company is growing faster than its industry."
    elif difference >= 0:
        status, score = "PASS", 65
        insight = f"Company growth ({pct(company_growth)}) is roughly in line with sector growth ({pct(sector_estimate)})."
        recommendation = "Neutral. The company is holding its ground without clear outperformance."
    elif difference >= -0.05:
        status, score = "WARN", 40
        insight = f"Company growth ({pct(company_growth)}) is slightly below sector growth ({pct(sector_estimate)})."
        recommendation = "Watch closely for competition or pricing pressure."
    else:
        status, score = "FAIL", 15
        insight = f"Company growth ({pct(company_growth)}) significantly trails sector growth ({pct(sector_estimate)})."
        recommendation = "Red flag. Investigate competitive positioning before investing."
    return _result(
        name, status, score, "Sector Growth (est.)", sector_estimate,
        "Company Revenue Growth (YoY)", company_growth, insight, recommendation,
    )


def linkage_2(f: FundamentalsData) -> LinkageResult:
    name = "Linkage 2: Revenue Growth vs Profit Growth"
    revenue_growth, earnings_growth = f.revenue_growth_yoy, f.earnings_growth_yoy
    if revenue_growth is None or earnings_growth is None:
        return _result(
            name, "N/A", 50, "Revenue Growth (YoY)", revenue_growth,
            "Earnings Growth (YoY)", earnings_growth,
            "Insufficient data to evaluate revenue-to-profit leverage.",
            "Check the last 2-3 annual reports for PAT versus revenue trend.",
        )
    difference = earnings_growth - revenue_growth
    if earnings_growth > revenue_growth and earnings_growth > 0:
        status, score = "PASS", 85
        insight = f"Profit growth ({pct(earnings_growth)}) exceeds revenue growth ({pct(revenue_growth)}), showing operating leverage."
        recommendation = "Excellent. Margins are expanding."
    elif abs(difference) < 0.03 and earnings_growth > 0:
        status, score = "PASS", 60
        insight = f"Profit growth ({pct(earnings_growth)}) is roughly in line with revenue growth ({pct(revenue_growth)})."
        recommendation = "Acceptable, but watch for margin compression."
    elif earnings_growth < revenue_growth and earnings_growth > 0:
        status, score = "WARN", 35
        insight = f"Revenue grew at {pct(revenue_growth)} but profit only grew at {pct(earnings_growth)}. Margins are compressing."
        recommendation = "Caution. Investigate the cost structure."
    else:
        status, score = "FAIL", 10
        insight = f"Revenue grew {pct(revenue_growth)} but earnings growth is {pct(earnings_growth)}."
        recommendation = "Red flag unless there is a clear one-time explanation."
    return _result(
        name, status, score, "Revenue Growth (YoY)", revenue_growth,
        "Earnings/Profit Growth (YoY)", earnings_growth, insight, recommendation,
    )


def linkage_3(f: FundamentalsData) -> LinkageResult:
    name = "Linkage 3: Profit (PAT) vs Cash Flow from Operations (CFO)"
    pat, cfo = f.pat, f.operating_cashflow
    if pat is None or cfo is None or pat == 0:
        return _result(
            name, "N/A", 50, "Net Profit (PAT)", pat, "Operating Cash Flow (CFO)", cfo,
            "Cannot calculate CFO/PAT ratio because data is missing.",
            "Check cash flow versus profit in the annual report.",
        )
    ratio = cfo / pat
    if ratio >= 1:
        status, score = "PASS", 90
        insight = f"CFO ({crore(cfo)}) is at least PAT ({crore(pat)}), with a cash conversion ratio of {ratio:.2f}x."
        recommendation = "Strong green flag: cash earnings match or exceed accounting earnings."
    elif ratio >= 0.75:
        status, score = "PASS", 65
        insight = f"CFO is {ratio:.2f}x PAT ({crore(pat)}); most profits are converting to cash."
        recommendation = "Acceptable. Monitor receivables and inventory."
    elif ratio >= 0.5:
        status, score = "WARN", 35
        insight = f"CFO is only {ratio:.2f}x PAT ({crore(pat)}); cash is being trapped in working capital."
        recommendation = "Caution. Investigate receivables and inventory growth."
    else:
        status, score = "FAIL", 10
        insight = f"CFO is only {ratio:.2f}x PAT ({crore(pat)}), a significant earnings-quality warning."
        recommendation = "Red flag. Require a clear explanation before investing."
    return _result(
        name, status, score, "Net Profit / PAT", pat, "Operating Cash Flow (CFO)", cfo,
        insight, recommendation,
    )


def linkage_4(f: FundamentalsData) -> LinkageResult:
    name = "Linkage 4: Operating Cash Flow vs Free Cash Flow (after CapEx)"
    cfo, fcf = f.operating_cashflow, f.free_cashflow
    if cfo is None or fcf is None or cfo == 0:
        return _result(
            name, "N/A", 50, "Operating Cash Flow (CFO)", cfo, "Free Cash Flow (FCF)", fcf,
            "Cannot evaluate CapEx intensity because data is missing.",
            "Check the cash flow statement for capital expenditure trends.",
        )
    ratio = fcf / cfo if cfo > 0 else 0
    if ratio >= 0.75:
        status, score = "PASS", 90
        insight = f"FCF ({crore(fcf)}) is {ratio:.0%} of CFO ({crore(cfo)}); the business is highly cash generative."
        recommendation = "Excellent. Capital efficiency supports dividends, buybacks, or reinvestment."
    elif ratio >= 0.5:
        status, score = "PASS", 65
        insight = f"FCF ({crore(fcf)}) is {ratio:.0%} of CFO ({crore(cfo)}), indicating moderate CapEx demands."
        recommendation = "Acceptable. Confirm CapEx is growth-oriented."
    elif ratio >= 0.25:
        status, score = "WARN", 35
        insight = f"FCF ({crore(fcf)}) is only {ratio:.0%} of CFO ({crore(cfo)}); CapEx consumes most operating cash."
        recommendation = "Caution. Verify growth CapEx versus maintenance CapEx."
    else:
        status, score = "FAIL", 10
        insight = f"FCF ({crore(fcf)}) is only {ratio:.0%} of CFO ({crore(cfo)}); very little cash remains for shareholders."
        recommendation = "Red flag unless there is a clear, time-bound end to heavy CapEx."
    return _result(
        name, status, score, "Operating Cash Flow (CFO)", cfo, "Free Cash Flow (FCF)", fcf,
        insight, recommendation,
    )


def build_four_linkages(
    fundamentals: FundamentalsData, sector_growth: Optional[float] = None
) -> FourLinkagesAnalysis:
    results = (
        linkage_1(fundamentals, sector_growth),
        linkage_2(fundamentals),
        linkage_3(fundamentals),
        linkage_4(fundamentals),
    )
    scores = [result.score for result in results if result.status != "N/A"]
    overall = int(statistics.mean(scores)) if scores else 50
    if overall >= 75:
        summary = "All four linkages are firing well. The company shows strong operating leverage, earnings quality, and capital efficiency."
    elif overall >= 55:
        summary = "Mixed signals across the four linkages. Strengths in some areas are offset by weaknesses in others."
    elif overall >= 35:
        summary = "Multiple linkages are broken. Significant caution is warranted until the weak areas improve."
    else:
        summary = "The 4 Linkages analysis reveals critical failures across the financial chain."
    return FourLinkagesAnalysis(
        overall_score=overall,
        linkage_1=results[0],
        linkage_2=results[1],
        linkage_3=results[2],
        linkage_4=results[3],
        summary=summary,
    )
