from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from .routers import sector, stock

app = FastAPI(
    title="Stock Fundamental Analyzer",
    description="Fundamental quality screening with the 4 Linkages Framework and additional signals",
    version="1.0.0",
)

app.include_router(stock.router)
app.include_router(sector.router)

FRONTEND_INDEX = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


@app.get("/")
def root() -> FileResponse:
    return FileResponse(FRONTEND_INDEX)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
