"""Test configuration and fixtures."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest


class MockResponse:
    """Mock httpx Response for testing."""

    def __init__(self, json_data: dict, status_code: int = 200, text: str = ""):
        self._json = json_data
        self.status_code = status_code
        self._text = text or json.dumps(json_data)

    def json(self):
        return self._json

    @property
    def text(self):
        return self._text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=MagicMock(),
                response=self,
            )


@pytest.fixture
def mock_httpx_client(monkeypatch: pytest.MonkeyPatch):
    """Create a mock httpx.AsyncClient for testing."""
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None

    # Patch httpx.AsyncClient
    import httpx as httpx_module
    monkeypatch.setattr(httpx_module, "AsyncClient", lambda **kwargs: mock_client)

    return mock_client


@pytest.fixture
def sample_bill_text() -> str:
    """Sample medical bill text for testing."""
    return """Date       Code    Description                    Charge
01/15/2024 99213   Office visit, established      $150.00
01/15/2024 80053   Comprehensive metabolic panel  $75.00
01/15/2024 36415   Venipuncture                   $25.00"""


@pytest.fixture
def mock_success_response():
    """Mock successful API response."""
    return MockResponse({
        "choices": [{
            "message": {
                "content": (
                    "DISCLAIMER: This is educational only.\n\n"
                    "1. 99213 — Office visit ($150): Standard follow-up visit.\n"
                    "2. 80053 — Metabolic panel ($75): Blood test.\n"
                    "3. 36415 — Venipuncture ($25): Blood draw.\n\n"
                    "DISCLAIMER: Not medical advice."
                )
            }
        }]
    })


@pytest.fixture
def mock_error_response():
    """Mock error API response."""
    return MockResponse({"error": "Model not found"}, status_code=404)