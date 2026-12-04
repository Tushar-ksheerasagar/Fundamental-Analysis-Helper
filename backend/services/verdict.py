from ..models.schemas import BuyVerdict, FundamentalsData, FourLinkagesAnalysis


def generate_verdict(
    fundamentals: FundamentalsData, linkages: FourLinkagesAnalysis
) -> BuyVerdict:
    score = linkages.overall_score
    risks: list[str] = []
    conditions: list[str] = []

    if fundamentals.pe_ratio is not None and fundamentals.pe_ratio > 50:
        risks.append(f"Expensive valuation: P/E of {fundamentals.pe_ratio:.1f}x")
    if fundamentals.debt_to_equity is not None and fundamentals.debt_to_equity > 1:
        risks.append(f"Elevated debt: D/E ratio of {fundamentals.debt_to_equity:.2f}x")
    if linkages.linkage_3.status == "FAIL":
        risks.append("Poor earnings quality: profits are not converting to cash")
    if linkages.linkage_4.status == "FAIL":
        risks.append("Capital intensive: almost no free cash remains after CapEx")
    if fundamentals.net_margin is not None and fundamentals.net_margin < 0.05:
        risks.append(f"Thin net margin: {fundamentals.net_margin * 100:.1f}%")

    if score < 55:
        conditions.append("Wait for two consecutive quarters of CFO above PAT before entering")
    if fundamentals.pe_ratio is not None and fundamentals.pe_ratio > 35:
        conditions.append("Buy only on a significant correction from recent highs")
    if linkages.linkage_1.status in ("FAIL", "WARN"):
        conditions.append("Confirm market share stabilization before investing")
    if linkages.linkage_2.status in ("FAIL", "WARN"):
        conditions.append("Look for margin recovery before committing capital")
    if not conditions:
        conditions = [
            "Current fundamentals support entering near the current market price",
            "Use a staggered entry rather than investing the full allocation at once",
        ]

    if score >= 75:
        verdict, confidence, entry, timeframe = (
            "BUY", "HIGH", "Current prices acceptable for long-term allocation.", "Long-term (3Y+)"
        )
    elif score >= 60:
        verdict, confidence, entry, timeframe = (
            "ACCUMULATE", "MEDIUM", "Buy on dips for better risk-reward.", "Medium-term (1-2Y)"
        )
    elif score >= 45:
        verdict, confidence, entry, timeframe = (
            "HOLD", "LOW", "Do not add at current levels; monitor weak linkages.", "Watch for 2 quarters"
        )
    elif score >= 30:
        verdict, confidence, entry, timeframe = (
            "WATCH", "LOW", "Track the stock but do not invest yet.", "Watch - no entry yet"
        )
    else:
        verdict, confidence, entry, timeframe = (
            "AVOID", "HIGH", "Avoid; multiple red flags indicate significant capital risk.", "Revisit after 4 quarters"
        )

    return BuyVerdict(
        verdict=verdict,
        confidence=confidence,
        score=score,
        buy_conditions=conditions,
        risk_factors=risks,
        suggested_entry=entry,
        timeframe=timeframe,
    )
