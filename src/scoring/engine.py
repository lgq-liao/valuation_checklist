from __future__ import annotations

from config import get_settings
from . import rules


def compute_scores(normalized_data: dict) -> dict:
    """
    Computes the overall score, subscores, and diagnostics from normalized data.
    """
    settings = get_settings()
    diagnostics = []
    
    # --- 1. Calculate individual rule scores ---
    
    # Financial Quality
    fcf_score = rules.score_fcf(normalized_data["fcf_ttm"], normalized_data["revenue_ttm"])
    diagnostics.append({"item": "fcf_ttm", "value": normalized_data["fcf_ttm"], "score": fcf_score})
    
    debt_score = rules.score_debt_level(normalized_data["total_debt"], normalized_data["ebitda_ttm"], normalized_data["cash"])
    diagnostics.append({"item": "debt_level", "value": "see details", "score": debt_score})

    # Valuation
    pe_score = rules.score_pe(normalized_data["pe_ttm"])
    diagnostics.append({"item": "pe_ttm", "value": normalized_data["pe_ttm"], "score": pe_score})

    pb_score = rules.score_pb(normalized_data["price_to_book"])
    diagnostics.append({"item": "price_to_book", "value": normalized_data["price_to_book"], "score": pb_score})

    # --- 2. Aggregate into bucket scores ---
    # For MVP, we use a simple average.
    
    subscores = {
        "financial_quality": (fcf_score + debt_score) / 2,
        "valuation": (pe_score + pb_score) / 2,
        # Stubbed scores for other buckets in the MVP
        "growth_momentum": 0.5,
        "moat": 0.5,
        "risk_liquidity": 0.5,
    }

    # --- 3. Calculate total score using weights from config ---
    
    total_score = 0
    for bucket, weight in settings.weights.items():
        total_score += subscores.get(bucket, 0.5) * weight

    # --- 4. Determine confidence level ---
    
    critical_fields = [
        "price", "market_cap", "revenue_ttm", "ebitda_ttm", "fcf_ttm", "total_debt"
    ]
    
    available_fields = sum(1 for field in critical_fields if normalized_data.get(field) is not None)
    confidence_ratio = available_fields / len(critical_fields)
    
    if confidence_ratio == 1.0:
        confidence = "high"
    elif confidence_ratio >= 0.6:
        confidence = "medium"
    else:
        confidence = "low"

    # --- 5. Assemble final output ---
    
    return {
        "symbol": normalized_data.get("symbol"),
        "price": normalized_data.get("price"),
        "currency": normalized_data.get("currency"),
        "score_total": round(total_score * 100, 1),
        "subscores": {k: round(v * 100, 1) for k, v in subscores.items()},
        "diagnostics": diagnostics,
        "confidence": confidence,
        "data_sources": ["yfinance"],
    }