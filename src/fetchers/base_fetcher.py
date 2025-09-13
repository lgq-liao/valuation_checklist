from __future__ import annotations

from abc import ABC, abstractmethod


class DataUnavailableError(Exception):
    """Custom exception for when a fetcher cannot retrieve data."""

    pass


class BaseFetcher(ABC):
    """Abstract base class for data fetchers."""

    @abstractmethod
    def fetch(self, symbol: str) -> dict:
        """
        Fetch all required data for a symbol and return it as a dictionary.
        The keys in the returned dictionary are provider-specific and will be
        normalized later.

        Raises:
            DataUnavailableError: If data cannot be fetched.
        """
        raise NotImplementedError
