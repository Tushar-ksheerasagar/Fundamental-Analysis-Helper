<div align="center">

# 📊 Fundamental Analysis Helper

**A developer tool for evaluating stocks using the 4 Linkages Framework.**
Connects live Yahoo Finance data to interpretive verdicts across valuation, profitability, and cash flow.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Yahoo Finance](https://img.shields.io/badge/yfinance-live%20data-6001D2?style=for-the-badge&logo=yahoo&logoColor=white)
![Markets](https://img.shields.io/badge/Markets-NSE%20%7C%20BSE%20%7C%20NYSE%20%7C%20NASDAQ-FF6B35?style=for-the-badge)
![License](https://img.shields.io/badge/Purpose-Educational%20Only-00E5A0?style=for-the-badge)

</div>

---

> [!WARNING]
> **Disclaimer:** This project is for educational and informational purposes only. Scores, verdicts, entry notes, and estimates are **not financial advice** and are not a recommendation to buy or sell any security. Market data may be delayed, incomplete, or inaccurate — always verify independently.

---

## 📋 Table of Contents

- [✨ Features](#-features)
- [🔗 The 4 Linkages Framework](#-the-4-linkages-framework)
- [🗂 Project Structure](#-project-structure)
- [⚙️ Requirements](#-requirements)
- [🚀 Getting Started](#-getting-started)
- [🌐 API Reference](#-api-reference)
- [⚠️ Data & Limitations](#-data--limitations)

---

## ✨ Features

| | Feature | Description |
|---|---------|-------------|
| 🔍 | **Smart Company Search** | Search by name or ticker with live autocomplete. Supports partial matching and common aliases. |
| 🌏 | **Multi-Market Coverage** | Analyze Indian equities (NSE/BSE) and US-listed stocks (NYSE/NASDAQ) from a single interface. |
| 📊 | **Fundamental Metrics** | Valuation, profitability, growth, balance sheet, and cash flow — all surfaced in one view. |
| 🔗 | **4 Linkages + 6 Signals** | Adds return on capital, debt service, margin trend, dilution, and working-capital checks to the core framework. |
| ⚖️ | **Quality and Valuation Views** | Separates business-quality scoring from a cautious, uncalibrated valuation flag and reports data coverage. |
| 📡 | **Live Sector Benchmarks** | Uses configured peers when enough data is available; does not invent a default sector-growth rate. |

---

## 🔗 The 4 Linkages Framework

The analysis engine scores four core financial relationships plus six additional fundamental signals. Annual growth, profit, and cash-flow comparisons use the latest annual statement period where data is available.

```
Industry Growth  ──▶  Revenue Growth  ──▶  PAT  ──▶  CFO  ──▶  FCF (after CapEx)
       [1]                  [2]              [3]        [4]
```

| # | Linkage | What it checks |
|:-:|---------|----------------|
| **1** | 🏭 Industry growth → Revenue growth | Is the company growing faster or slower than its sector peers? |
| **2** | 📈 Revenue growth → Earnings growth | Is top-line growth translating into bottom-line improvement? |
| **3** | 💰 PAT → Cash Flow from Operations | Is reported profit backed by real operating cash generation? |
| **4** | 🏗 CFO → Free Cash Flow (after CapEx) | Does operating cash survive capital expenditure demands? |

> [!NOTE]
> Missing data is excluded rather than assigned a neutral score. The result reports the percentage of signals that could be scored. A sector-growth comparison is unavailable when fewer than two configured peers have data; no default growth estimate is substituted.
> The app returns `INSUFFICIENT_DATA` when fewer than half of its signals are scoreable. Financial institutions also require a dedicated banking/insurance model before a meaningful verdict is available.

### Additional fundamental signals

| Signal | What it checks |
|--------|----------------|
| Return on invested capital | Approximate annual ROIC from reported operating income, taxes, and balance sheets. |
| Growth vs. incremental ROIC | Whether recent investment is associated with returns on incremental capital. |
| Debt-service capacity | Net debt/EBITDA and interest coverage where available; not applied to financial institutions. |
| Operating-margin trend | Change across the latest two annual periods. |
| Share dilution | Change in diluted average shares across annual periods. |
| Working-capital intensity | Change in operating working capital relative to revenue. |

---

## 🗂 Project Structure

```
fundamental-analysis-helper/
│
├── backend/
│   ├── main.py                 # FastAPI application entry point
│   ├── requirements.txt        # Python dependencies
│   │
│   ├── models/
│   │   └── schemas.py          # Pydantic response models
│   │
│   ├── routers/                # API route handlers
│   │   ├── stock.py            #   → /api/stock
│   │   └── sector.py           #   → /api/sector
│   │
│   └── services/               # Data-fetching and analysis logic
│       ├── fetcher.py          #   → yfinance data retrieval
│       ├── fundamental.py      #   → Annual metric calculations
│       ├── linkages.py         #   → Core linkages and added signals
│       ├── sector.py           #   → Peer-based sector growth
│       └── verdict.py          #   → Quality result and valuation flag
│
├── frontend/
    └── index.html              # Single-page browser interface
└── tests/
    └── test_analysis.py        # Focused tests for calculations and verdict safeguards
```

---

## ⚙️ Requirements

- 🐍 **Python 3.10 or later**
- 🌐 **Internet access** — all financial data is fetched live from Yahoo Finance at runtime

---

## 🚀 Getting Started

### Step 1 — Create and activate a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 2 — Install backend dependencies

```powershell
python -m pip install -r backend\requirements.txt
```

### Step 3 — Start the API server

Run from the **project root**. The `--reload` flag enables hot-reloading during development.

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

| Resource | URL |
|----------|-----|
| 🟢 App | `http://localhost:8000` |
| 🩺 Health check | `http://localhost:8000/health` |
| 📄 Swagger UI | `http://localhost:8000/docs` |

The frontend is served by FastAPI at `/`; it uses the same origin for API requests.

### Deploy to Render

The repository includes `render.yaml`; the simplest setup is to create a Render Blueprint from this repository and review the service settings before applying. If configuring a Web Service manually, use the project root as its root directory and set:

- **Build command:** `pip install -r backend/requirements.txt`
- **Start command:** `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- **Health check path:** `/health`

The root `.python-version` file pins Python 3.12 for the deployed dependencies. No environment variables are required. The same service hosts the frontend and API, so no separate frontend URL or CORS configuration is needed.

### Run the tests

From the project root:

```powershell
python -m unittest discover -s tests -v
```

---

## 🌐 API Reference

**Base URL:** `http://localhost:8000`

---

### `GET /`

Serves the frontend application. Use `/health` to check API service status.

---

### `GET /api/search`

Returns autocomplete suggestions for a company name or ticker.

**Query parameters:**

| Parameter | Type | Constraints |
|-----------|------|-------------|
| `query` | `string` | 2–64 characters |

```http
GET /api/search?query=Apple
GET /api/search?query=Reliance
```

---

### `GET /api/stock/{ticker}`

Returns the full analysis for a ticker — company profile, fundamental metrics, 4 Linkages scores, risks, and verdict.

```http
GET /api/stock/RELIANCE
GET /api/stock/TCS
GET /api/stock/AAPL
```

**Response includes:**
- 🏢 Company profile (name, sector, market cap, exchange)
- 📊 Fundamental metrics (valuation, annual growth, ROIC, leverage, margins, cash flow, dilution)
- 🔗 4 core linkage scores plus six additional signals (unavailable signals are not scored)
- ⚖️ Business-quality score, data coverage, valuation flag, risks, and conditions to monitor

---

### `GET /api/sector/{sector}`

Returns the estimated revenue growth rate for a given sector, derived from the median of a configured peer basket when at least two peers return data.

Returns `null` when the sector is unsupported or peer coverage is insufficient; the analysis does not substitute a default growth estimate.

```http
GET /api/sector/Technology
GET /api/sector/Banking
GET /api/sector/Consumer
```

---

## ⚠️ Data & Limitations

> [!CAUTION]
> Understand these constraints before drawing any conclusions from the output.

| ⚡ | **Live data only** | All data is fetched at runtime via `yfinance`. No data is bundled — no internet, no results. |
|---|---|---|
| 🕳 | **Coverage gaps** | Field availability varies by company, market, and quarter. Missing metrics show as `N/A`. |
| 🎲 | **Heuristic scoring** | Thresholds are uncalibrated heuristics. ROIC uses an illustrative reference, not company-specific WACC. |
| 💹 | **Valuation limits** | P/E and EV/EBITDA flags are simple screens, not peer/history comparisons or fair-value estimates. |
| 🧪 | **No backtest** | The scoring model has not been validated against point-in-time historical fundamentals or future returns. |
| 🖥 | **Hosting** | The frontend is served by the FastAPI app; it must be deployed with the backend. |
| 📌 | **Static peer basket** | Sector peers are configured lists, exclude the analyzed ticker, and may not represent niche industries. |

---

<div align="center">

Built with FastAPI · yfinance · vanilla JS &nbsp;|&nbsp; For educational use only &nbsp;|&nbsp; Not financial advice

</div>
