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
| 🔗 | **4 Linkages Analysis** | Structured scoring across four financial relationships that test whether headline numbers hold up. |
| ⚖️ | **Verdict & Risk Summary** | Rules-based overall score, verdict label, identified risks, and conditions to monitor. |
| 📡 | **Live Sector Benchmarks** | Peer-based sector revenue growth estimates fetched at runtime — no stale static data. |

---

## 🔗 The 4 Linkages Framework

The analysis engine tests four financial relationships in sequence. Each linkage asks whether a company's headline number is validated by the number downstream. A rules-based score is computed across all four and combined into a single verdict.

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
> Missing data reduces score reliability. Sector growth estimates derived from fewer than two peers fall back to a **10% default** — treat linkage 1 as approximate in those cases.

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
│       └── analyzer.py         #   → 4 Linkages scoring engine
│
└── frontend/
    └── index.html              # Single-page browser interface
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
| 🟢 API | `http://localhost:8000` |
| 📄 Swagger UI | `http://localhost:8000/docs` |

### Step 4 — Open the frontend

Open `frontend/index.html` directly in a browser. It connects to the API at `http://localhost:8000` by default.

**Try searching for:** `Reliance` · `Tata Motors` · `Infosys` · `Apple` · `AAPL` · `TSLA`

---

## 🌐 API Reference

**Base URL:** `http://localhost:8000`

---

### `GET /`

Returns API status and version.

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
- 📊 Fundamental metrics (PE, PB, ROE, ROCE, D/E, revenue, PAT, CFO, FCF)
- 🔗 4 Linkages scores (one per linkage, with pass/fail and delta)
- ⚖️ Overall verdict, risk flags, and conditions to monitor

---

### `GET /api/sector/{sector}`

Returns the estimated revenue growth rate for a given sector, derived from the median of a configured peer basket.

Falls back to a **10% estimate** when the sector is unsupported or fewer than two peers return usable data.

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
| 🎲 | **Heuristic scoring** | Linkage thresholds and verdict rules are approximations — not a formal valuation model. |
| 🖥 | **Local dev only** | The frontend is hard-coded to `http://localhost:8000` and is not production-ready. |
| 📌 | **Static peer basket** | Sector peers are a fixed list and may not represent niche or rapidly evolving sectors. |

---

<div align="center">

Built with FastAPI · yfinance · vanilla JS &nbsp;|&nbsp; For educational use only &nbsp;|&nbsp; Not financial advice

</div>
