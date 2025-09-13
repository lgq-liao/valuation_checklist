from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel


class ApiKeys(BaseModel):
    alpha_vantage: str | None = None
    finnhub: str | None = None


class Providers(BaseModel):
    order: list[str]


class Settings(BaseModel):
    weights: dict[str, float]
    thresholds: dict[str, float]
    wacc_fallback: float
    providers: Providers
    api_keys: ApiKeys


@lru_cache
def get_settings() -> Settings:
    config_path = Path(__file__).parents[1] / "config.yaml"
    with open(config_path, "r") as f:
        config_data = yaml.safe_load(f)

    # Explicitly remove api_keys from YAML data if present, as they should come from the environment.
    if "api_keys" in config_data:
        del config_data["api_keys"]

    # Create an ApiKeys object by reading from environment variables.
    env_api_keys = ApiKeys(
        alpha_vantage=os.getenv("ALPHA_VANTAGE_API_KEY"),
        finnhub=os.getenv("FINNHUB_API_KEY"),
    )

    # Inject the environment-loaded keys into the data to be validated by Pydantic.
    config_data["api_keys"] = env_api_keys

    return Settings(**config_data)
