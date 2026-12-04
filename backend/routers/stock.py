from fastapi import APIRouter, HTTPException, Query

from ..models.schemas import StockAnalysisResponse
from ..services.fetcher import resolve_ticker, safe_get, search_ticker_suggestions
from ..services.fundamental import build_fundamentals, build_profile
from ..services.linkages import build_four_linkages
from ..services.sector import get_live_sector_growth
from ..services.verdict import generate_verdict

router = APIRouter(prefix="/api", tags=["stock"])

@router.get("/search")
async def search_stocks(
    query: str = Query(min_length=2, max_length=64),
) -> list[dict[str, str]]:
    try:
        return search_ticker_suggestions(query)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Stock search failed: {exc}") from exc


@router.get("/stock/{ticker}", response_model=StockAnalysisResponse)
async def analyze_stock(ticker: str) -> StockAnalysisResponse:
    query = ticker.strip()
    if not query or len(query) > 64:
        raise HTTPException(status_code=400, detail="Enter a stock symbol or company name (up to 64 characters).")
    try:
        normalized, raw = resolve_ticker(query)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch data: {exc}") from exc

    info = raw.get("info", {})
    if not info or not info.get("symbol"):
        raise HTTPException(status_code=404, detail=f"No listed stock found for '{query}'.")

    profile = build_profile(info, normalized)
    fundamentals = build_fundamentals(raw)
    sector_growth = get_live_sector_growth(profile.sector, normalized)
    linkages = build_four_linkages(fundamentals, sector_growth, profile.sector)
    verdict = generate_verdict(fundamentals, linkages)

    return StockAnalysisResponse(
        profile=profile,
        fundamentals=fundamentals,
        four_linkages=linkages,
        verdict=verdict,
        last_price=safe_get(info, "currentPrice") or safe_get(info, "regularMarketPrice"),
        fifty_two_week_high=safe_get(info, "fiftyTwoWeekHigh"),
        fifty_two_week_low=safe_get(info, "fiftyTwoWeekLow"),
        analyst_target=safe_get(info, "targetMeanPrice"),
        beta=safe_get(info, "beta"),
    )
