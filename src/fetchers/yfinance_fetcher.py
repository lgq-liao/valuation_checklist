from __future__ import annotations

import requests
from .base_fetcher import BaseFetcher, DataUnavailableError


class YFinanceFetcher(BaseFetcher):
    """Fetcher implementation for yfinance."""

    def __init__(self):
        """
        Initializes the fetcher with a requests.Session to improve reliability
        and reduce the chances of being rate-limited by Yahoo Finance.
        """
        self.session = requests.Session()
        # Set a common user-agent to mimic a browser
        self.session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

    def fetch(self, symbol: str) -> dict:
        """
        Fetch data using yfinance.

        Returns a dictionary with provider-specific keys.
        """
        try:
            import yfinance as yf
        except ImportError:
            raise RuntimeError(
                "yfinance is not installed. Please run 'pip install yfinance'."
            ) from None

        # Pass the shared session to the Ticker object
        ticker = yf.Ticker(symbol, session=self.session)

        # .info can be unreliable or slow, but it's the main source for many fields
        info = ticker.info
        if not info or info.get("trailingEps") is None: # Check for a key field
            raise DataUnavailableError(f"Could not retrieve data for {symbol} from yfinance.")

        # Fetch financials and balance sheet for more robust data
        financials = ticker.financials
        balance_sheet = ticker.balance_sheet

        # Combine all data sources into one dictionary
        data = {
            "info": info,
            "financials": financials,
            "balance_sheet": balance_sheet,
        }

        return data
