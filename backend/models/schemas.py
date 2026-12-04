from typing import Optional

from pydantic import BaseModel, Field


class CompanyProfile(BaseModel):
    ticker: str
    name: str
    sector: str
    industry: str
    country: str
    market_cap: Optional[float] = None
    description: Optional[str] = None
    website: Optional[str] = None
    employees: Optional[int] = None
    exchange: Optional[str] = None


class FundamentalsData(BaseModel):
    financial_period: Optional[str] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    ps_ratio: Optional[float] = None
    ev_ebitda: Optional[float] = None
    peg_ratio: Optional[float] = None
    gross_margin: Optional[float] = None
    operating_margin: Optional[float] = None
    net_margin: Optional[float] = None
    roe: Optional[float] = None
    roa: Optional[float] = None
    roce: Optional[float] = None
    revenue_growth_yoy: Optional[float] = None
    earnings_growth_yoy: Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_ratio: Optional[float] = None
    quick_ratio: Optional[float] = None
    interest_coverage: Optional[float] = None
    operating_cashflow: Optional[float] = None
    free_cashflow: Optional[float] = None
    capex: Optional[float] = None
    pat: Optional[float] = None
    revenue_ttm: Optional[float] = None
    earnings_ttm: Optional[float] = None
    roic: Optional[float] = None
    incremental_roic: Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None
    operating_margin_change: Optional[float] = None
    diluted_share_growth: Optional[float] = None
    working_capital_intensity_change: Optional[float] = None


class LinkageResult(BaseModel):
    name: str
    status: str
    score: Optional[int] = None
    metric_a_label: str
    metric_a_value: Optional[float] = None
    metric_b_label: str
    metric_b_value: Optional[float] = None
    insight: str
    recommendation: str


class FourLinkagesAnalysis(BaseModel):
    overall_score: int
    linkage_1: LinkageResult
    linkage_2: LinkageResult
    linkage_3: LinkageResult
    linkage_4: LinkageResult
    additional_linkages: list[LinkageResult] = Field(default_factory=list)
    data_coverage_pct: int
    summary: str


class BuyVerdict(BaseModel):
    verdict: str
    confidence: str
    score: int
    valuation_signal: str
    data_coverage_pct: int
    buy_conditions: list[str]
    risk_factors: list[str]
    suggested_entry: str
    timeframe: str


class StockAnalysisResponse(BaseModel):
    profile: CompanyProfile
    fundamentals: FundamentalsData
    four_linkages: FourLinkagesAnalysis
    verdict: BuyVerdict
    last_price: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    analyst_target: Optional[float] = None
    beta: Optional[float] = None
