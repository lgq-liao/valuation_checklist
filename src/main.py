from __future__ import annotations

import argparse
import json
import sys

from cache import get_from_cache, set_to_cache
from config import get_settings
from fetchers.alpha_vantage_fetcher import AlphaVantageFetcher
from fetchers.base_fetcher import DataUnavailableError
from fetchers.finnhub_fetcher import FinnhubFetcher
from fetchers.yfinance_fetcher import YFinanceFetcher
from normalizer import normalize_alpha_vantage, normalize_finnhub, normalize_yfinance
from scoring.engine import compute_scores
from tenacity import RetryError
from utils import retry_fetch


@retry_fetch
def _fetch_with_retry(fetcher_instance, symbol: str) -> dict:
    """A wrapper around the fetcher to apply retry logic."""
    return fetcher_instance.fetch(symbol)


FETCHER_MAP = {
    "yfinance": YFinanceFetcher,
    "alpha_vantage": AlphaVantageFetcher,
    "finnhub": FinnhubFetcher,
}
NORMALIZER_MAP = {
    "yfinance": normalize_yfinance,
    "alpha_vantage": normalize_alpha_vantage,
    "finnhub": normalize_finnhub,
}


def get_score(symbol: str) -> dict:
    """
    Orchestrates the process of fetching, normalizing, and scoring a stock symbol.
    """
    settings = get_settings()
    raw_data = None
    used_provider = None

    # --- 1. Fetch data, trying providers in order ---
    for provider_name in settings.providers.order:
        cache_key = f"{provider_name}_{symbol}"
        raw_data = get_from_cache(cache_key)

        if raw_data:
            print(f"INFO: Using cached data for {symbol} from '{provider_name}'", file=sys.stderr)
            used_provider = provider_name
            break  # Exit loop on cache hit

        print(f"INFO: Attempting to fetch fresh data for {symbol} from '{provider_name}'", file=sys.stderr)
        try:
            fetcher_class = FETCHER_MAP.get(provider_name)
            if not fetcher_class:
                print(f"WARNING: Unknown provider '{provider_name}' in config, skipping.", file=sys.stderr)
                continue

            fetcher_instance = fetcher_class()
            raw_data = _fetch_with_retry(fetcher_instance, symbol)
            set_to_cache(cache_key, raw_data)
            used_provider = provider_name
            print(f"INFO: Successfully fetched data from '{provider_name}'", file=sys.stderr)
            break  # Exit loop on successful fetch
        except (RetryError, DataUnavailableError, ValueError) as e:
            print(f"WARNING: Failed to fetch from '{provider_name}': {e}", file=sys.stderr)
            continue  # Try next provider

    if not raw_data:
        return {"error": f"Failed to fetch data for {symbol} from all configured providers."}

    # 2. Normalize
    normalizer_func = NORMALIZER_MAP[used_provider]
    normalized_data = normalizer_func(raw_data)
    normalized_data["symbol"] = symbol.upper()

    # 3. Score
    result = compute_scores(normalized_data)
    result["data_sources"] = [used_provider]

    return result


def main() -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Calculate a valuation checklist score for a stock symbol."
    )
    parser.add_argument(
        "--symbol", required=True, help="Stock symbol to evaluate (e.g., AAPL)."
    )
    args = parser.parse_args()

    score_output = get_score(args.symbol)

    # Pretty-print the JSON output
    print(json.dumps(score_output, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())