from __future__ import annotations

import json
import logging
import sys

from requests.exceptions import HTTPError
from tenacity import retry, stop_after_attempt, wait_exponential

# Configure a logger to show retry attempts in the console
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)
log.addHandler(logging.StreamHandler(sys.stderr))

# Define which exceptions should trigger a retry.
# yfinance can raise HTTPError for 4xx/5xx, or JSONDecodeError if it gets an HTML error page instead of JSON.
RETRYABLE_EXCEPTIONS = (HTTPError, json.JSONDecodeError)


def _log_before_retry(retry_state):
    """Log a warning before retrying."""
    log.warning(
        f"Rate limited or transient error detected. Retrying in {retry_state.next_action.sleep:.2f} seconds... "
        f"(Attempt {retry_state.attempt_number})"
    )


# Define the retry strategy using a tenacity decorator.
# This will:
# - Wait exponentially between retries (1s, 2s, 4s, ...), up to a max of 60s.
# - Stop after 5 attempts.
# - Only retry on the specified exceptions.
retry_fetch = retry(
    wait=wait_exponential(multiplier=1, min=1, max=60),
    stop=stop_after_attempt(5),
    retry=lambda rs: isinstance(rs.outcome.exception(), RETRYABLE_EXCEPTIONS),
    before_sleep=_log_before_retry,
)