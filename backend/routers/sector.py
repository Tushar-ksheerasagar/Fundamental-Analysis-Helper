from fastapi import APIRouter

from ..services.sector import get_live_sector_growth

router = APIRouter(prefix="/api", tags=["sector"])


@router.get("/sector/{sector}")
async def get_sector(sector: str) -> dict[str, object]:
    normalized = sector.strip()
    growth = get_live_sector_growth(normalized, "")
    return {
        "sector": normalized,
        "estimated_growth": growth,
        "source": "Median current revenue growth of yfinance peer companies",
    }
