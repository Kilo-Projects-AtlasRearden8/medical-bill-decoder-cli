"""Tests for the OpenAI-compatible client."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import httpx
import pytest

from medical_bill_decoder.client import DecoderError, OpenAICompatibleClient


@pytest.mark.asyncio
async def test_client_defaults(monkeypatch: pytest.MonkeyPatch):
    """Test client uses defaults when no args or env vars provided."""
    monkeypatch.delenv("MEDICAL_BILL_BASE_URL", raising=False)
    monkeypatch.delenv("MEDICAL_BILL_MODEL", raising=False)
    monkeypatch.delenv("MEDICAL_BILL_TIMEOUT", raising=False)
    monkeypatch.delenv("MEDICAL_BILL_API_KEY", raising=False)

    client = OpenAICompatibleClient()
    assert client.base_url == "http://localhost:11434/v1"
    assert client.model == "llama3.2"
    assert client.timeout == 60.0
    assert client.api_key is None
    await client.close()


@pytest.mark.asyncio
async def test_client_env_vars(monkeypatch: pytest.MonkeyPatch):
    """Test client reads from environment variables."""
    monkeypatch.setenv("MEDICAL_BILL_BASE_URL", "http://custom:8080/v1")
    monkeypatch.setenv("MEDICAL_BILL_MODEL", "custom-model")
    monkeypatch.setenv("MEDICAL_BILL_TIMEOUT", "30")
    monkeypatch.setenv("MEDICAL_BILL_API_KEY", "test-key")

    client = OpenAICompatibleClient()
    assert client.base_url == "http://custom:8080/v1"
    assert client.model == "custom-model"
    assert client.timeout == 30.0
    assert client.api_key == "test-key"
    await client.close()


@pytest.mark.asyncio
async def test_client_explicit_args(monkeypatch: pytest.MonkeyPatch):
    """Test explicit args override env vars."""
    monkeypatch.setenv("MEDICAL_BILL_BASE_URL", "http://env:8080/v1")
    monkeypatch.setenv("MEDICAL_BILL_MODEL", "env-model")

    client = OpenAICompatibleClient(
        base_url="http://explicit:9000/v1",
        model="explicit-model",
        timeout=45.0,
        api_key="explicit-key",
    )
    assert client.base_url == "http://explicit:9000/v1"
    assert client.model == "explicit-model"
    assert client.timeout == 45.0
    assert client.api_key == "explicit-key"
    await client.close()


@pytest.mark.asyncio
async def test_chat_success(mock_httpx_client, mock_success_response):
    """Test successful chat completion."""
    mock_httpx_client.post.return_value = mock_success_response

    client = OpenAICompatibleClient()
    messages = [{"role": "user", "content": "Hello"}]
    result = await client.chat(messages)

    assert "Office visit" in result
    assert "Metabolic panel" in result
    await client.close()

    # Verify request
    mock_httpx_client.post.assert_called_once()
    call_args = mock_httpx_client.post.call_args
    assert call_args.kwargs["json"]["model"] == "llama3.2"
    assert call_args.kwargs["json"]["messages"] == messages
    assert call_args.kwargs["json"]["temperature"] == 0.3


@pytest.mark.asyncio
async def test_chat_with_api_key(mock_httpx_client, mock_success_response, monkeypatch: pytest.MonkeyPatch):
    """Test chat includes Authorization header when API key provided."""
    monkeypatch.setenv("MEDICAL_BILL_API_KEY", "secret-key")
    mock_httpx_client.post.return_value = mock_success_response

    client = OpenAICompatibleClient()
    await client.chat([{"role": "user", "content": "Hi"}])

    call_args = mock_httpx_client.post.call_args
    assert call_args.kwargs["headers"]["Authorization"] == "Bearer secret-key"
    await client.close()


@pytest.mark.asyncio
async def test_chat_http_error(mock_httpx_client, mock_error_response):
    """Test chat raises DecoderError on HTTP error."""
    mock_httpx_client.post.return_value = mock_error_response

    client = OpenAICompatibleClient()
    with pytest.raises(DecoderError) as exc_info:
        await client.chat([{"role": "user", "content": "Hi"}])

    assert "404" in str(exc_info.value)
    await client.close()


@pytest.mark.asyncio
async def test_chat_connection_error(mock_httpx_client):
    """Test chat raises DecoderError on connection failure."""
    mock_httpx_client.post.side_effect = httpx.ConnectError("Connection refused")

    client = OpenAICompatibleClient()
    with pytest.raises(DecoderError) as exc_info:
        await client.chat([{"role": "user", "content": "Hi"}])

    assert "Could not connect" in str(exc_info.value)
    await client.close()


@pytest.mark.asyncio
async def test_chat_invalid_response(mock_httpx_client):
    """Test chat raises DecoderError on malformed response."""
    mock_httpx_client.post.return_value = MockResponse({"choices": []})

    client = OpenAICompatibleClient()
    with pytest.raises(DecoderError) as exc_info:
        await client.chat([{"role": "user", "content": "Hi"}])

    assert "Unexpected response format" in str(exc_info.value)
    await client.close()


@pytest.mark.asyncio
async def test_client_context_manager(mock_httpx_client, mock_success_response):
    """Test client works as async context manager."""
    mock_httpx_client.post.return_value = mock_success_response

    async with OpenAICompatibleClient() as client:
        result = await client.chat([{"role": "user", "content": "Hi"}])
        assert "Office visit" in result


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