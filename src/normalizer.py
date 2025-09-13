from __future__ import annotations

import pandas as pd


def normalize_yfinance(data: dict) -> dict:
    """
    Normalizes the raw data dictionary from YFinanceFetcher into a canonical schema.
    """
    info = data.get("info", {})
    financials = data.get("financials", pd.DataFrame())
    balance_sheet = data.get("balance_sheet", pd.DataFrame())

    # Helper to safely get the latest value from a DataFrame
    def get_latest(df: pd.DataFrame, key: str) -> float | None:
        if not df.empty and key in df.index:
            # Get the most recent non-NaN value
            latest_val = df.loc[key].dropna().iloc[0] if not df.loc[key].dropna().empty else None
            return float(latest_val) if latest_val is not None else None
        return None

    # Safely get values from the 'info' dictionary
    market_cap = info.get("marketCap")
    total_debt = info.get("totalDebt")
    fcf = info.get("freeCashflow")

    # For some values, financial statements are more reliable
    revenue_ttm = get_latest(financials, "Total Revenue")
    ebitda_ttm = get_latest(financials, "EBITDA")
    net_income_ttm = get_latest(financials, "Net Income")
    cash = get_latest(balance_sheet, "Cash And Cash Equivalents")

    # If fcf or debt not in info, try statements (might be under different names)
    if fcf is None:
        capex = get_latest(financials, "Capital Expenditure")
        op_cashflow = get_latest(financials, "Total Cash From Operating Activities")
        if capex is not None and op_cashflow is not None:
            fcf = op_cashflow + capex # Capex is usually negative

    if total_debt is None:
        total_debt = get_latest(balance_sheet, "Total Debt")

    return {
        "price": info.get("currentPrice"),
        "currency": info.get("currency"),
        "market_cap": market_cap,
        "revenue_ttm": revenue_ttm,
        "ebitda_ttm": ebitda_ttm,
        "net_income_ttm": net_income_ttm,
        "fcf_ttm": fcf,
        "cash": cash,
        "total_debt": total_debt,
        "pe_ttm": info.get("trailingPE"),
        "price_to_book": info.get("priceToBook"),
        # These are harder to get reliably from yfinance free tier, stubbed as None
        "roic": None,
        "revenue_cagr_3y": None,
    }


def normalize_alpha_vantage(data: dict) -> dict:
    """Normalizes the raw data dictionary from AlphaVantageFetcher into a canonical schema."""
    overview = data.get("overview", pd.DataFrame())
    income = data.get("income_statement", pd.DataFrame())
    balance = data.get("balance_sheet", pd.DataFrame())
    cashflow = data.get("cash_flow", pd.DataFrame())
    quote = data.get("quote", pd.DataFrame())

    # Helper to safely convert string values from API to float
    def to_float(val: str | None) -> float | None:
        if val is None or val in ("None", "-"):
            return None
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    # Helper to get the most recent value from an annual financial statement
    def get_latest_statement_val(df: pd.DataFrame, key: str) -> float | None:
        if not df.empty and key in df.columns:
            return to_float(df[key].iloc[0])
        return None

    # Calculate FCF = Operating Cashflow - Capex
    op_cashflow = get_latest_statement_val(cashflow, "operatingCashflow")
    capex = get_latest_statement_val(cashflow, "capitalExpenditures")
    fcf = None
    if op_cashflow is not None and capex is not None:
        fcf = op_cashflow - capex

    # Extract fields from the various dataframes
    overview_series = overview.iloc[0] if not overview.empty else pd.Series(dtype=object)
    quote_series = quote.iloc[0] if not quote.empty else pd.Series(dtype=object)

    return {
        "price": to_float(quote_series.get("05. price")),
        "currency": overview_series.get("Currency"),
        "market_cap": to_float(overview_series.get("MarketCapitalization")),
        "revenue_ttm": to_float(overview_series.get("RevenueTTM")),
        "ebitda_ttm": to_float(overview_series.get("EBITDA")),
        "net_income_ttm": get_latest_statement_val(income, "netIncome"),
        "fcf_ttm": fcf,
        "cash": get_latest_statement_val(balance, "cashAndCashEquivalentsAtCarryingValue"),
        "total_debt": get_latest_statement_val(balance, "totalLiabilities"),  # Proxy for total debt
        "pe_ttm": to_float(overview_series.get("PERatio")),
        "price_to_book": to_float(overview_series.get("PriceToBookRatio")),
        "roic": None,  # Not available in free tier
        "revenue_cagr_3y": None,  # Requires historical data to compute
    }


def normalize_finnhub(data: dict) -> dict:
    """Normalizes the raw data dictionary from FinnhubFetcher into a canonical schema."""
    profile = data.get("profile", {})
    quote = data.get("quote", {})
    # The actual metrics are nested inside the 'metric' key
    metrics = data.get("metrics", {}).get("metric", {})

    # Finnhub provides many TTM values directly, which is very convenient
    return {
        "price": quote.get("c"),  # 'c' is for current price
        "currency": profile.get("currency"),
        "market_cap": metrics.get("marketCapitalization"),
        "revenue_ttm": metrics.get("revenueTTM"),
        "ebitda_ttm": metrics.get("ebitdaTTM"),
        "net_income_ttm": metrics.get("netIncomeTTM"),
        "fcf_ttm": metrics.get("freeCashFlowTTM"),
        "cash": metrics.get("cashAndShortTermInvestments"),
        "total_debt": metrics.get("longTermDebtTotal"), # Often a good proxy
        "pe_ttm": metrics.get("peTTM"),
        "price_to_book": metrics.get("pbAnnual"),
        # Finnhub provides ROIC, which is a great improvement
        "roic": metrics.get("roicAnnual"),
        # This can be calculated from historical financials if needed, but is complex.
        # For now, we'll leave it as None.
        "revenue_cagr_3y": None,
    }