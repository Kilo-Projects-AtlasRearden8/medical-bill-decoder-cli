"""Tests for the decoder module."""

from __future__ import annotations

import pytest

from medical_bill_decoder.client import DecoderError
from medical_bill_decoder.decoder import decode_bill, parse_bill_text


class MockClient:
    """Mock client for testing decode_bill without HTTP."""

    def __init__(self, response: str):
        self._response = response
        self.closed = False

    async def chat(self, messages):
        return self._response

    async def close(self):
        self.closed = True


@pytest.mark.asyncio
async def test_decode_bill_success():
    """Test successful bill decoding."""
    mock_response = (
        "DISCLAIMER: Educational only.\n\n"
        "1. 99213 — Office visit ($150): Standard follow-up.\n\n"
        "DISCLAIMER: Not medical advice."
    )
    client = MockClient(mock_response)

    result = await decode_bill("Sample bill", client=client)

    assert "DISCLAIMER" in result
    assert "99213" in result
    assert "Office visit" in result
    assert client.closed


@pytest.mark.asyncio
async def test_decode_bill_includes_disclaimer():
    """Test that output includes disclaimer."""
    client = MockClient("Explanation here")

    result = await decode_bill("Bill", client=client)

    assert result.startswith("⚠️  DISCLAIMER:")
    assert result.endswith("may contain errors.")


@pytest.mark.asyncio
async def test_decode_bill_passes_messages():
    """Test that decode_bill passes correct messages to client."""
    captured_messages: list = []
    mock_response = "Explanation"

    class CapturingClient:
        async def chat(self, messages):
            captured_messages.extend(messages)
            return mock_response

        async def close(self):
            pass

    client = CapturingClient()
    await decode_bill("Test bill", client=client)

    assert len(captured_messages) == 2
    assert captured_messages[0]["role"] == "system"
    assert "medical billing educator" in captured_messages[0]["content"].lower()
    assert captured_messages[1]["role"] == "user"
    assert "Test bill" in captured_messages[1]["content"]


@pytest.mark.asyncio
async def test_decode_bill_closes_client_on_error():
    """Test client is closed even when chat raises error."""
    class FailingClient:
        async def chat(self, messages):
            raise DecoderError("API failed")

        async def close(self):
            self.closed = True

    client = FailingClient()
    with pytest.raises(DecoderError):
        await decode_bill("Bill", client=client)

    assert client.closed


def test_parse_bill_text_simple():
    """Test parsing simple bill format."""
    text = """99213 Office visit $150.00
80053 Metabolic panel $75.00"""

    items = parse_bill_text(text)

    assert len(items) == 2
    assert items[0]["code"] == "99213"
    assert items[0]["charge"] == "$150.00"
    assert items[1]["code"] == "80053"
    assert items[1]["charge"] == "$75.00"


def test_parse_bill_text_with_dates():
    """Test parsing bill with dates."""
    text = """01/15/2024 99213 Office visit $150.00
01/15/2024 80053 Metabolic panel $75.00"""

    items = parse_bill_text(text)

    assert len(items) == 2
    assert items[0]["code"] == "99213"
    assert "Office visit" in items[0]["description"]


def test_parse_bill_text_no_codes():
    """Test parsing text without recognizable codes."""
    text = """Some random text
Without codes"""

    items = parse_bill_text(text)
    assert items == []


def test_parse_bill_text_empty():
    """Test parsing empty text."""
    items = parse_bill_text("")
    assert items == []

    items = parse_bill_text("   \n  \n")
    assert items == []