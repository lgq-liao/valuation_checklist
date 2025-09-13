from __future__ import annotations

from config import get_settings

settings = get_settings()


def score_fcf(fcf_ttm: float | None, revenue_ttm: float | None) -> float:
    """Scores based on Free Cash Flow. Returns 0.0, 0.5, or 1.0."""
    if fcf_ttm is None or revenue_ttm is None or revenue_ttm == 0:
        return 0.5  # Neutral score for missing data
    if fcf_ttm >= 0:
        return 1.0
    if fcf_ttm / revenue_ttm >= settings.thresholds["fcf_to_revenue_min_for_half_score"]:
        return 0.5
    return 0.0


def score_debt_level(total_debt: float | None, ebitda_ttm: float | None, cash: float | None) -> float:
    """Scores based on Net Debt to EBITDA ratio."""
    if total_debt is None or ebitda_ttm is None or cash is None:
        return 0.5 # Neutral
    if ebitda_ttm <= 0:
        return 0.0 # Negative EBITDA with debt is very risky

    net_debt = total_debt - cash
    if net_debt <= 0:
        return 1.0 # Net cash position

    ratio = net_debt / ebitda_ttm
    if ratio < settings.thresholds["net_debt_to_ebitda_good"]:
        return 1.0
    if ratio < settings.thresholds["net_debt_to_ebitda_bad"]:
        return 0.5
    return 0.0


def score_pe(pe_ttm: float | None) -> float:
    """Scores based on absolute P/E ratio."""
    if pe_ttm is None or pe_ttm <= 0:
        return 0.0 # Not profitable or data missing
    if pe_ttm < settings.thresholds["pe_good"]:
        return 1.0
    if pe_ttm < settings.thresholds["pe_bad"]:
        return 0.5
    return 0.0


def score_pb(pb: float | None) -> float:
    """Scores based on P/B ratio."""
    if pb is None or pb <= 0:
        return 0.5 # Neutral for missing data or negative book value
    if pb < settings.thresholds["pb_good"]:
        return 1.0
    if pb < settings.thresholds["pb_bad"]:
        return 0.5
    return 0.0
