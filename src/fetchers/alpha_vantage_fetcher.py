from __future__ import annotations

from config import get_settings

from .base_fetcher import BaseFetcher, DataUnavailableError


class AlphaVantageFetcher(BaseFetcher):
    """Fetcher for Alpha Vantage."""

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.api_keys.alpha_vantage
        if not self.api_key or self.api_key == "YOUR_API_KEY_HERE":
            raise ValueError("Alpha Vantage API key is not configured in config.yaml")

        try:
            from alpha_vantage.fundamentaldata import FundamentalData
            from alpha_vantage.timeseries import TimeSeries
        except ImportError:
            raise RuntimeError(
                "alpha-vantage is not installed. Please run 'pip install alpha-vantage'."
            ) from None

        # Use pandas output format for easier normalization
        self.fd = FundamentalData(key=self.api_key, output_format="pandas")
        self.ts = TimeSeries(key=self.api_key, output_format="pandas")

    def fetch(self, symbol: str) -> dict:
        """Fetch data using Alpha Vantage by combining multiple API calls."""
        try:
            # Make calls to different endpoints to gather all required data
            overview, _ = self.fd.get_company_overview(symbol)
            income, _ = self.fd.get_income_statement_annual(symbol)
            balance, _ = self.fd.get_balance_sheet_annual(symbol)
            cashflow, _ = self.fd.get_cash_flow_annual(symbol)
            quote, _ = self.ts.get_quote_endpoint(symbol)
        except Exception as e:
            raise DataUnavailableError(f"Failed to fetch data for {symbol} from Alpha Vantage: {e}") from e

        if overview.empty:
            raise DataUnavailableError(f"Could not retrieve company overview for {symbol} from Alpha Vantage.")

        return {
            "overview": overview,
            "income_statement": income,
            "balance_sheet": balance,
            "cash_flow": cashflow,
            "quote": quote,
        }