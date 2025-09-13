from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# Add the 'src' directory to the Python path to allow direct imports.
# This is necessary because we are running this script from the project root directory.
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

try:
    from main import get_score
except ImportError as e:
    print(
        "Error: Could not import 'get_score' from 'src/main.py'. "
        "Ensure this script is in the project root directory.",
        file=sys.stderr,
    )
    print(f"Details: {e}", file=sys.stderr)
    sys.exit(1)


def score_universe(universe_file: Path) -> pd.DataFrame:
    """
    Reads a CSV file of symbols, scores each one using the main application's
    logic, and returns a DataFrame with the scores.

    Args:
        universe_file: Path to the CSV file containing symbols.

    Returns:
        A pandas DataFrame with an added 'Score' column.
    """
    if not universe_file.exists():
        raise FileNotFoundError(f"Universe file not found at: {universe_file}")

    # Read the CSV, assuming the first column is the symbol and second is the name.
    df = pd.read_csv(universe_file, header=None, names=["Symbol", "Name"])

    scores = []
    total_symbols = len(df)

    print(f"Starting to score {total_symbols} symbols from '{universe_file.name}'...")

    for i, row in df.iterrows():
        symbol = row["Symbol"]
        # Print progress to stderr to keep stdout clean for potential piping.
        print(f"[{i + 1}/{total_symbols}] Scoring {symbol}...", file=sys.stderr)

        # Call the main scoring function directly.
        result = get_score(symbol)

        # Extract the score, defaulting to None if there's an error or it's missing.
        score = result.get("score_total")
        scores.append(score)

    # Add the new 'Score' column to the DataFrame.
    df["Score"] = scores

    print("\nScoring complete.", file=sys.stderr)
    return df


def main() -> int:
    """CLI entrypoint for the universe scoring client."""
    parser = argparse.ArgumentParser(
        description="Run the valuation checklist score for a universe of symbols from a CSV file."
    )
    parser.add_argument(
        "--file",
        required=True,
        help="Path to the universe CSV file (e.g., symbols/universe_us.csv).",
    )
    args = parser.parse_args()

    try:
        scored_df = score_universe(Path(args.file))
        # Print the final DataFrame to the console.
        print(scored_df.to_string(index=False))
    except (FileNotFoundError, Exception) as e:
        print(f"An error occurred: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())