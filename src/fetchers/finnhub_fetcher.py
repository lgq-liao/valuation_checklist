from __future__ import annotations

from config import get_settings

from .base_fetcher import BaseFetcher, DataUnavailableError


class FinnhubFetcher(BaseFetcher):
    """Fetcher for Finnhub."""

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.api_keys.finnhub
        if not self.api_key or self.api_key == "YOUR_FINNHUB_API_KEY":
            raise ValueError("Finnhub API key is not configured in config.yaml")

        try:
            import finnhub
        except ImportError:
            raise RuntimeError(
                "finnhub-python is not installed. Please run 'pip install finnhub-python'."
            ) from None

        self.client = finnhub.Client(api_key=self.api_key)

    def fetch(self, symbol: str) -> dict:
        """Fetch data using the Finnhub API."""
        try:
            profile = self.client.company_profile2(symbol=symbol)
            quote = self.client.quote(symbol=symbol)
            # 'all' gets a wide range of metrics including TTM values
            metrics = self.client.company_basic_financials(symbol, "all")
        except Exception as e:
            # Finnhub's client can raise a generic Exception on errors
            raise DataUnavailableError(f"Failed to fetch data for {symbol} from Finnhub: {e}") from e

        # A valid company profile must have a name
        if not profile or not profile.get("name"):
            raise DataUnavailableError(f"Could not retrieve company profile for {symbol} from Finnhub.")

        return {
            "profile": profile,
            "quote": quote,
            "metrics": metrics,
        }