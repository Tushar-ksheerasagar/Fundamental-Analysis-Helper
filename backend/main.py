from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import sector, stock

app = FastAPI(
    title="Stock Fundamental Analyzer",
    description="4 Linkages Framework analysis via yfinance",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stock.router)
app.include_router(sector.router)


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "running", "docs": "/docs"}
