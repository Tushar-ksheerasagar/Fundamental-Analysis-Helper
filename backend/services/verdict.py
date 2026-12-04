from ..models.schemas import BuyVerdict, FundamentalsData, FourLinkagesAnalysis


def _valuation_signal(fundamentals: FundamentalsData) -> str:
    multiples = [
        value
        for value in (fundamentals.pe_ratio, fundamentals.ev_ebitda)
        if value is not None and value > 0
    ]
    if not multiples:
        return "UNAVAILABLE"
    if (
        fundamentals.pe_ratio is not None
        and fundamentals.pe_ratio > 35
    ) or (
        fundamentals.ev_ebitda is not None
        and fundamentals.ev_ebitda > 25
    ):
        return "STRETCHED"
    return "NO_EXTREME_MULTIPLE_FLAG"


def generate_verdict(
    fundamentals: FundamentalsData, linkages: FourLinkagesAnalysis
) -> BuyVerdict:
    score = linkages.overall_score
    valuation_signal = _valuation_signal(fundamentals)
    risks: list[str] = []
    conditions: list[str] = []

    if valuation_signal == "STRETCHED":
        risks.append(
            "A simple P/E or EV/EBITDA screen is elevated; this is not a peer- or history-adjusted valuation."
        )
    if (
        fundamentals.net_debt_to_ebitda is not None
        and fundamentals.net_debt_to_ebitda > 4
    ):
        risks.append(
            f"High net debt relative to EBITDA ({fundamentals.net_debt_to_ebitda:.2f}x)."
        )
    if fundamentals.interest_coverage is not None and fundamentals.interest_coverage < 2:
        risks.append(
            f"Low interest coverage ({fundamentals.interest_coverage:.2f}x)."
        )
    if fundamentals.pat is not None and fundamentals.pat <= 0:
        risks.append("The latest reported annual net income is non-positive.")
    if fundamentals.diluted_share_growth is not None and fundamentals.diluted_share_growth > 0.03:
        risks.append(
            f"Diluted share count increased {fundamentals.diluted_share_growth * 100:.1f}% year over year."
        )
    if (
        fundamentals.operating_margin_change is not None
        and fundamentals.operating_margin_change < -0.02
    ):
        risks.append("Operating margin contracted by more than two percentage points.")
    if linkages.data_coverage_pct < 100:
        risks.append(
            f"Only {linkages.data_coverage_pct}% of the framework's signals had enough data to score."
        )

    if score < 55:
        conditions.append("Review the failing signals and confirm whether they persist across several reporting periods.")
    if valuation_signal == "STRETCHED":
        conditions.append(
            "Compare valuation with relevant peers, the company's own history, and normalized cash flows."
        )
    if linkages.data_coverage_pct < 70:
        conditions.append(
            "Verify missing or inconsistent figures in company filings before relying on this screen."
        )
    if not conditions:
        conditions.append(
            "Review the full analysis and independent filings; this rules-based screen does not estimate fair value."
        )

    if linkages.data_coverage_pct < 50:
        verdict = "INSUFFICIENT_DATA"
        confidence = "LOW"
        entry = "No conclusion: fewer than half of the framework's signals were available."
        timeframe = "Reassess when comparable financial data is available"
    else:
        if score >= 75:
            verdict, entry, timeframe = (
                "BUY",
                "Quality signals are strong; assess valuation separately.",
                "Long-term research horizon",
            )
        elif score >= 60:
            verdict, entry, timeframe = (
                "ACCUMULATE",
                "Quality signals are mixed-to-positive; review valuation and risks.",
                "Medium-term research horizon",
            )
        elif score >= 45:
            verdict, entry, timeframe = (
                "HOLD",
                "Monitor the weaker signals and their next reported periods.",
                "Review after upcoming reports",
            )
        elif score >= 30:
            verdict, entry, timeframe = (
                "WATCH",
                "Several quality signals need improvement or verification.",
                "No conclusion until signals improve",
            )
        else:
            verdict, entry, timeframe = (
                "AVOID",
                "Multiple quality signals are weak; investigate the underlying causes.",
                "Reassess after material changes",
            )

        if valuation_signal == "STRETCHED" and verdict in ("BUY", "ACCUMULATE"):
            verdict = "HOLD"
            entry = "Quality may be strong, but the simple valuation screen is elevated."
        if (
            (
                fundamentals.net_debt_to_ebitda is not None
                and fundamentals.net_debt_to_ebitda > 4
            )
            or (
                fundamentals.interest_coverage is not None
                and fundamentals.interest_coverage < 2
            )
        ) and verdict in ("BUY", "ACCUMULATE"):
            verdict = "WATCH"
            entry = "Elevated debt risk needs review before drawing a positive conclusion."

        if linkages.data_coverage_pct < 60:
            confidence = "LOW"
        elif linkages.data_coverage_pct < 80:
            confidence = "MEDIUM"
        else:
            confidence = "HIGH"

    return BuyVerdict(
        verdict=verdict,
        confidence=confidence,
        score=score,
        valuation_signal=valuation_signal,
        data_coverage_pct=linkages.data_coverage_pct,
        buy_conditions=conditions,
        risk_factors=risks,
        suggested_entry=entry,
        timeframe=timeframe,
    )
