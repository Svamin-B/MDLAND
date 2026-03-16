"""Application configuration from environment variables."""

from __future__ import annotations

import os
from typing import List


def _str(value: str | None, default: str) -> str:
    return (value or "").strip() or default


def _list(value: str | None, default: List[str]) -> List[str]:
    if not value or not value.strip():
        return default
    return [s.strip() for s in value.split(",") if s.strip()]


# CORS
CORS_ORIGINS: List[str] = _list(os.environ.get("CORS_ORIGINS"), ["http://localhost:5173"])

# Logging
LOG_LEVEL: str = _str(os.environ.get("LOG_LEVEL"), "INFO")

# Optional API key (if set, requests must include X-API-Key header)
API_KEY: str | None = _str(os.environ.get("API_KEY"), "") or None

# Mock 271: path to a file containing a 271 response (optional). If not set, built-in sample is used.
MOCK_271_FILE: str | None = _str(os.environ.get("MOCK_271_FILE"), "") or None

# Eligibility request timeout (seconds) for 271 provider (e.g. clearinghouse call)
ELIGIBILITY_TIMEOUT_SECONDS: float = float(os.environ.get("ELIGIBILITY_TIMEOUT_SECONDS", "30"))

# 270/271 clearinghouse: if URL is set, we send 270 and use response as 271
CLEARINGHOUSE_URL: str | None = _str(os.environ.get("CLEARINGHOUSE_URL"), "") or None
CLEARINGHOUSE_API_KEY: str | None = _str(os.environ.get("CLEARINGHOUSE_API_KEY"), "") or None
# Optional 270 envelope IDs (some clearinghouses require specific sender/receiver/payer)
CLEARINGHOUSE_SENDER_ID: str = _str(os.environ.get("CLEARINGHOUSE_SENDER_ID"), "MDLAND")
CLEARINGHOUSE_RECEIVER_ID: str = _str(os.environ.get("CLEARINGHOUSE_RECEIVER_ID"), "CLEARING")
CLEARINGHOUSE_PAYER_ID: str | None = _str(os.environ.get("CLEARINGHOUSE_PAYER_ID"), "") or None
CLEARINGHOUSE_PROVIDER_ID: str | None = _str(os.environ.get("CLEARINGHOUSE_PROVIDER_ID"), "") or None
