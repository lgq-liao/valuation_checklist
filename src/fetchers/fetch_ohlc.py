from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, date
import re
from pathlib import Path
from typing import Literal

import pandas as pd

from config import get_settings
from dateutil.relativedelta import relativedelta


def fetch_ohlc_yfinance(symbol: str, start_date: date) -> pd.DataFrame:
    """Fetch daily OHLC using yfinance from start_date (inclusive) to today and return a normalized DataFrame.

    Output columns: symbol, date, open, high, low, close, volume
    """
    try:
        import yfinance as yf  # Local import to avoid hard dependency if unused
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("yfinance is not installed. Please install dependencies.") from exc

    ticker = yf.Ticker(symbol)
    # Fetch from start_date until now with daily interval
    df = ticker.history(start=start_date, interval="1d", auto_adjust=False)

    if df.empty:
        raise ValueError(f"No data returned by yfinance for symbol '{symbol}'.")

    # Normalize
    df = df.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
        }
    )

    # Ensure index is date and create a 'date' column (YYYY-MM-DD)
    df = df.reset_index()
    # yfinance uses 'Date' or 'Datetime' depending on interval; normalize
    date_col = "Date" if "Date" in df.columns else ("Datetime" if "Datetime" in df.columns else None)
    if date_col is None:
        raise ValueError("Unexpected yfinance output: missing Date/Datetime column")

    df["date"] = pd.to_datetime(df[date_col]).dt.date.astype(str)

    # Select and order columns
    df = df[["date", "open", "high", "low", "close", "volume"]]
    df.insert(0, "symbol", symbol.upper())

    # Sort ascending by date
    df = df.sort_values("date").reset_index(drop=True)
    return df


def fetch_ohlc_alpha_vantage(symbol: str, api_key: str | None, start_date: date) -> pd.DataFrame:
    """Fetch daily OHLC using Alpha Vantage and return normalized DataFrame starting from start_date.

    Requires ALPHA_VANTAGE_API_KEY.
    Output columns: symbol, date, open, high, low, close, volume
    """
    if not api_key:
        raise RuntimeError(
            "Alpha Vantage requires an API key. Set ALPHA_VANTAGE_API_KEY in your environment or .env."
        )

    try:
        from alpha_vantage.timeseries import TimeSeries  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("alpha-vantage is not installed. Please install dependencies.") from exc

    ts = TimeSeries(key=api_key, output_format="pandas")
    data, _meta = ts.get_daily(symbol=symbol, outputsize="full")

    if data.empty:
        raise ValueError(f"No data returned by Alpha Vantage for symbol '{symbol}'.")

    # data columns are like: '1. open', '2. high', '3. low', '4. close', '5. volume'
    df = data.rename(
        columns={
            "1. open": "open",
            "2. high": "high",
            "3. low": "low",
            "4. close": "close",
            "5. volume": "volume",
        }
    ).copy()

    # Index is date string; convert and filter by start_date
    df = df.reset_index().rename(columns={"date": "date_raw", "index": "date_raw"})
    df["date"] = pd.to_datetime(df["date_raw"]).dt.date

    df = df[df["date"] >= start_date]

    df["date"] = df["date"].astype(str)

    df = df[["date", "open", "high", "low", "close", "volume"]]
    df.insert(0, "symbol", symbol.upper())
    df = df.sort_values("date").reset_index(drop=True)
    return df


def compute_start_date_from_window(window: str) -> date:
    """Parse a window string like '30d', '12w', '6m', '2y' into a start date.

    Uses calendar-aware months/years via relativedelta.
    """
    if not window:
        return datetime.utcnow().date() - relativedelta(years=1)

    pattern = r"^(\d+)\s*([dwmy])$"
    match = re.match(pattern, window.strip().lower())
    if not match:
        raise ValueError("--range must be like '30d', '12w', '6m', or '1y'.")

    amount = int(match.group(1))
    unit = match.group(2)

    today = datetime.utcnow().date()
    if unit == "d":
        return today - timedelta(days=amount)
    if unit == "w":
        return today - timedelta(weeks=amount)
    if unit == "m":
        return today - relativedelta(months=amount)
    if unit == "y":
        return today - relativedelta(years=amount)
    # Should never happen due to regex
    return today - relativedelta(years=1)


def save_dataframe_to_csv(dataframe: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(output_path, index=False)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch and normalize daily OHLC data for a specified range.")
    parser.add_argument("--symbol", required=True, help="Ticker symbol, e.g., AAPL")
    parser.add_argument(
        "--provider",
        choices=["yfinance", "alpha_vantage"],
        default="yfinance",
        help="Data provider to use",
    )
    parser.add_argument(
        "--range",
        default="1y",
        help="How much history to fetch: e.g., 30d, 12w, 6m, 1y",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output CSV path. If omitted, prints the first and last 5 rows.",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    symbol: str = args.symbol
    provider: Literal["yfinance", "alpha_vantage"] = args.provider
    window: str = args.range
    output: str | None = args.output

    settings = get_settings()

    # Determine start date from window
    start_date = compute_start_date_from_window(window)

    if provider == "yfinance":
        df = fetch_ohlc_yfinance(symbol, start_date)
    else:
        df = fetch_ohlc_alpha_vantage(symbol, settings.api_keys.alpha_vantage, start_date)

    if output:
        output_path = Path(output)
        save_dataframe_to_csv(df, output_path)
        print(f"Saved {len(df)} rows to {output_path}")
    else:
        # Show a concise preview
        with pd.option_context("display.max_rows", 10, "display.width", 120):
            print(df.head(5))
            print("...")
            print(df.tail(5))

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
