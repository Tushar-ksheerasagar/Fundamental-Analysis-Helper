import unittest
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

from backend.main import app
from backend.models.schemas import FundamentalsData
from backend.services.fetcher import search_ticker_suggestions
from backend.services.fundamental import build_fundamentals
from backend.services.linkages import build_four_linkages
from backend.services.sector import get_live_sector_growth
from backend.services.verdict import generate_verdict


class DeploymentRouteTests(unittest.TestCase):
    def test_root_serves_frontend(self) -> None:
        response = TestClient(app).get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("<title>Stock Fundamental Analyzer</title>", response.text)

    def test_health_check(self) -> None:
        response = TestClient(app).get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class TickerSearchTests(unittest.TestCase):
    @patch("backend.services.fetcher.yf.Search")
    def test_suggestions_include_equities_only(self, search) -> None:
        search.return_value.quotes = [
            {
                "symbol": "TCS.NS",
                "longname": "Tata Consultancy Services Limited",
                "exchange": "NSI",
                "quoteType": "EQUITY",
            },
            {
                "symbol": "TCS",
                "shortname": "TCS ETF",
                "exchange": "NMS",
                "quoteType": "ETF",
            },
        ]

        result = search_ticker_suggestions("tcs")

        search.assert_called_once_with("tcs", max_results=8)
        self.assertEqual(
            result,
            [
                {
                    "symbol": "TCS.NS",
                    "name": "Tata Consultancy Services Limited",
                    "exchange": "NSI",
                }
            ],
        )


class FundamentalCalculationTests(unittest.TestCase):
    def test_annual_metrics_use_matching_statement_periods(self) -> None:
        periods = pd.to_datetime(["2025-12-31", "2024-12-31", "2023-12-31"])
        financials = pd.DataFrame(
            [
                [120.0, 100.0, 80.0],
                [12.0, 10.0, 8.0],
                [18.0, 15.0, 12.0],
                [3.0, 2.5, 2.0],
                [15.0, 12.5, 10.0],
                [10.0, 9.5, 9.0],
                [-2.0, -1.8, -1.5],
            ],
            index=[
                "Total Revenue",
                "Net Income",
                "Operating Income",
                "Tax Provision",
                "Pretax Income",
                "Diluted Average Shares",
                "Interest Expense",
            ],
            columns=periods,
        )
        cashflow = pd.DataFrame(
            [[15.0, 13.0], [-5.0, -4.0]],
            index=["Operating Cash Flow", "Capital Expenditure"],
            columns=periods[:2],
        )
        balance_sheet = pd.DataFrame(
            [
                [30.0, 28.0],
                [50.0, 45.0],
                [10.0, 8.0],
                [15.0, 13.0],
                [10.0, 9.0],
                [9.0, 8.0],
            ],
            index=[
                "Total Debt",
                "Stockholders Equity",
                "Cash And Cash Equivalents",
                "Accounts Receivable",
                "Inventory",
                "Accounts Payable",
            ],
            columns=periods[:2],
        )

        result = build_fundamentals(
            {
                "info": {
                    "totalDebt": 30,
                    "totalCash": 10,
                    "ebitda": 10,
                    "trailingPE": 20,
                },
                "financials": financials,
                "cashflow": cashflow,
                "balance_sheet": balance_sheet,
            }
        )

        self.assertEqual(result.financial_period, "2025-12-31")
        self.assertAlmostEqual(result.revenue_growth_yoy, 0.2)
        self.assertAlmostEqual(result.earnings_growth_yoy, 0.2)
        self.assertEqual(result.operating_cashflow, 15.0)
        self.assertEqual(result.free_cashflow, 10.0)
        self.assertAlmostEqual(result.roic, 14.4 / 67.5)
        self.assertAlmostEqual(result.incremental_roic, 2.4 / 5.0)
        self.assertAlmostEqual(result.net_debt_to_ebitda, 2.0)
        self.assertAlmostEqual(result.interest_coverage, 9.0)
        self.assertAlmostEqual(result.diluted_share_growth, 10 / 9.5 - 1)

    def test_growth_is_unavailable_when_prior_period_was_not_positive(self) -> None:
        financials = pd.DataFrame(
            [[10.0, -5.0], [1.0, -1.0]],
            index=["Total Revenue", "Net Income"],
            columns=pd.to_datetime(["2025-12-31", "2024-12-31"]),
        )
        result = build_fundamentals({"info": {}, "financials": financials})

        self.assertIsNone(result.revenue_growth_yoy)
        self.assertIsNone(result.earnings_growth_yoy)

    def test_income_and_cash_flow_are_aligned_to_the_latest_shared_period(self) -> None:
        financial_periods = pd.to_datetime(["2025-12-31", "2024-12-31", "2023-12-31"])
        financials = pd.DataFrame(
            [[120.0, 100.0, 80.0], [12.0, 10.0, 8.0]],
            index=["Total Revenue", "Net Income"],
            columns=financial_periods,
        )
        cashflow = pd.DataFrame(
            [[9.0, 8.0], [-3.0, -2.0]],
            index=["Operating Cash Flow", "Capital Expenditure"],
            columns=financial_periods[1:],
        )

        result = build_fundamentals(
            {"info": {}, "financials": financials, "cashflow": cashflow}
        )

        self.assertEqual(result.financial_period, "2024-12-31")
        self.assertEqual(result.pat, 10.0)
        self.assertEqual(result.operating_cashflow, 9.0)
        self.assertEqual(result.free_cashflow, 6.0)
        self.assertAlmostEqual(result.revenue_growth_yoy, 0.25)

    def test_growth_is_unavailable_when_statement_years_are_not_consecutive(self) -> None:
        financials = pd.DataFrame(
            [[120.0, 80.0], [12.0, 8.0]],
            index=["Total Revenue", "Net Income"],
            columns=pd.to_datetime(["2025-12-31", "2023-12-31"]),
        )

        result = build_fundamentals({"info": {}, "financials": financials})

        self.assertIsNone(result.revenue_growth_yoy)
        self.assertIsNone(result.earnings_growth_yoy)


class SectorEstimateTests(unittest.TestCase):
    @patch("backend.services.sector._peer_revenue_growth")
    def test_sector_median_excludes_the_analyzed_company(self, peer_growth) -> None:
        peer_growth.side_effect = lambda symbol: {
            "MSFT": 0.1,
            "NVDA": 0.2,
            "ORCL": 0.3,
            "ADBE": 0.4,
        }.get(symbol)

        estimate = get_live_sector_growth("Technology", "AAPL")

        self.assertAlmostEqual(estimate, 0.25)
        self.assertNotIn("AAPL", [call.args[0] for call in peer_growth.call_args_list])

    @patch("backend.services.sector._peer_revenue_growth")
    def test_sector_growth_is_unavailable_with_fewer_than_two_peers(
        self, peer_growth
    ) -> None:
        peer_growth.side_effect = lambda symbol: 0.1 if symbol == "MSFT" else None

        estimate = get_live_sector_growth("Technology", "AAPL")

        self.assertIsNone(estimate)


class LinkageAndVerdictTests(unittest.TestCase):
    def test_missing_peer_growth_is_not_replaced_with_a_default(self) -> None:
        fundamentals = FundamentalsData(
            revenue_growth_yoy=0.2,
            earnings_growth_yoy=0.2,
            pat=100,
            operating_cashflow=110,
            free_cashflow=80,
        )

        result = build_four_linkages(fundamentals)

        self.assertEqual(result.linkage_1.status, "N/A")
        self.assertIsNone(result.linkage_1.score)
        self.assertEqual(result.data_coverage_pct, 30)

    def test_stretched_valuation_caps_positive_quality_verdict(self) -> None:
        fundamentals = FundamentalsData(
            pe_ratio=40,
            revenue_growth_yoy=0.2,
            earnings_growth_yoy=0.25,
            pat=100,
            operating_cashflow=120,
            free_cashflow=100,
            roic=0.18,
            incremental_roic=0.2,
            net_debt_to_ebitda=0.5,
            interest_coverage=8,
            operating_margin_change=0.03,
            diluted_share_growth=0.0,
            working_capital_intensity_change=-0.02,
        )
        linkages = build_four_linkages(fundamentals, sector_growth=0.1)

        verdict = generate_verdict(fundamentals, linkages)

        self.assertGreaterEqual(linkages.overall_score, 75)
        self.assertEqual(verdict.verdict, "HOLD")
        self.assertEqual(verdict.valuation_signal, "STRETCHED")
        self.assertEqual(verdict.data_coverage_pct, 100)

    def test_low_coverage_returns_insufficient_data(self) -> None:
        fundamentals = FundamentalsData()
        linkages = build_four_linkages(fundamentals)

        verdict = generate_verdict(fundamentals, linkages)

        self.assertEqual(verdict.verdict, "INSUFFICIENT_DATA")
        self.assertEqual(verdict.confidence, "LOW")

    def test_financial_sector_does_not_receive_a_generic_verdict(self) -> None:
        fundamentals = FundamentalsData(
            pe_ratio=12,
            revenue_growth_yoy=0.2,
            earnings_growth_yoy=0.25,
            pat=100,
            operating_cashflow=120,
            free_cashflow=100,
            roic=0.18,
            incremental_roic=0.2,
            net_debt_to_ebitda=0.5,
            interest_coverage=8,
            operating_margin_change=0.03,
            diluted_share_growth=0.0,
            working_capital_intensity_change=-0.02,
        )
        linkages = build_four_linkages(
            fundamentals, sector_growth=0.1, sector="Financial Services"
        )

        verdict = generate_verdict(fundamentals, linkages)

        self.assertEqual(linkages.data_coverage_pct, 40)
        self.assertEqual(verdict.verdict, "INSUFFICIENT_DATA")


if __name__ == "__main__":
    unittest.main()
