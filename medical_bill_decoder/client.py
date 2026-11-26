"""OpenAI-compatible API client for medical bill decoding."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx


class DecoderError(Exception):
    """Raised when the decoder encounters an error."""


class OpenAICompatibleClient:
    """Client for OpenAI-compatible chat completion endpoints."""

    DEFAULT_BASE_URL = "http://localhost:11434/v1"
    DEFAULT_MODEL = "llama3.2"
    DEFAULT_TIMEOUT = 60.0

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        api_key: str | None = None,
    ):
        self.base_url = (
            base_url
            or os.environ.get("MEDICAL_BILL_BASE_URL")
            or self.DEFAULT_BASE_URL
        ).rstrip("/")
        self.model = model or os.environ.get("MEDICAL_BILL_MODEL") or self.DEFAULT_MODEL
        self.timeout = timeout or float(
            os.environ.get("MEDICAL_BILL_TIMEOUT", self.DEFAULT_TIMEOUT)
        )
        self.api_key = api_key or os.environ.get("MEDICAL_BILL_API_KEY")

        self._client = httpx.AsyncClient(timeout=self.timeout)

    async def chat(self, messages: list[dict[str, str]]) -> str:
        """Send a chat completion request and return the response content."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": 0.3,
        }

        try:
            response = await self._client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise DecoderError(
                f"API request failed: {e.response.status_code} - {e.response.text}"
            ) from e
        except httpx.RequestError as e:
            raise DecoderError(f"Could not connect to {self.base_url}: {e}") from e

        try:
            data: dict[str, Any] = response.json()
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise DecoderError(f"Unexpected response format: {e}") from e

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()