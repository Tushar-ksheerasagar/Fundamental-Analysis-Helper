# Fundamental Analysis Helper

A lightweight stock-analysis app built with FastAPI and a vanilla HTML/CSS/JavaScript frontend. It retrieves company and financial-statement data through Yahoo Finance (`yfinance`), then presents key fundamentals and an interpretation using the **4 Linkages Framework**.

> **Disclaimer:** This project is for educational and informational purposes only. Its scores, verdicts, estimates, and suggested entry notes are not financial advice or a recommendation to buy or sell securities. Market data may be delayed, incomplete, or inaccurate; verify important information independently.

## Features

- Search for a company by name or ticker, with autocomplete suggestions.
- Analyze supported Indian (NSE/BSE) and US-listed equities.
- Review valuation, profitability, growth, balance-sheet, and cash-flow metrics.
- Compare four financial linkages:
  1. Industry growth vs. company revenue growth
  2. Revenue growth vs. earnings growth
  3. Profit after tax (PAT) vs. cash flow from operations (CFO)
  4. CFO vs. free cash flow after capital expenditure (CapEx)
- See a rules-based summary score, verdict, risks, and conditions to monitor.
- Query live peer-based sector growth estimates for supported sectors.

## Requirements

- Python 3.10 or later
- Internet access for Yahoo Finance data

## Run locally

From the project root, create and activate a virtual environment, then install the backend dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Start the API from the project root:

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open `frontend\index.html` in a browser and search for a company or ticker (for example, `Reliance`, `Tata Motors`, `Apple`, or `AAPL`). The frontend connects to the API at `http://localhost:8000`. Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | API status |
| `GET` | `/api/search?query={query}` | Equity autocomplete suggestions (query must be 2–64 characters) |
| `GET` | `/api/stock/{ticker}` | Company profile, fundamentals, 4 Linkages analysis, and verdict |
| `GET` | `/api/sector/{sector}` | Estimated sector revenue growth |

For example, after starting the server:

```text
http://localhost:8000/api/stock/RELIANCE
http://localhost:8000/api/search?query=Apple
http://localhost:8000/api/sector/Technology
```

Sector growth uses the median current revenue-growth values available from a configured peer basket for the relevant market. If the sector is unsupported or fewer than two peers return data, the analyzer uses a 10% estimate. This estimate and the resulting linkage score should be treated as approximate.

## Project structure

```text
backend/
  main.py                 FastAPI application
  models/schemas.py       Response models
  routers/                Stock and sector API routes
  services/               Data fetching and analysis logic
  requirements.txt        Python dependencies
frontend/
  index.html              Single-page browser interface
```

## Data and limitations

- Financial information is retrieved at runtime from Yahoo Finance through `yfinance`; no data is bundled with this project.
- Data availability, field names, and coverage vary across companies and markets. Missing metrics may appear as `N/A`.
- The 4 Linkages calculations and verdict thresholds are heuristic, not a valuation model. They do not account for every industry-specific factor or investor's circumstances.
- The frontend is configured for local development and expects the API at `http://localhost:8000`.
