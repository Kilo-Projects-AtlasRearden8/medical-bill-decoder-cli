"""Tests for the CLI module."""

from __future__ import annotations

import sys
import tempfile

import pytest

from medical_bill_decoder.cli import build_parser, main_async, read_input
from medical_bill_decoder.client import DecoderError


def test_parser_help():
    """Test argument parser help."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--help"])


def test_parser_version():
    """Test version flag."""
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--version"])
    assert exc_info.value.code == 0


def test_parser_file_arg():
    """Test --file argument."""
    parser = build_parser()
    args = parser.parse_args(["--file", "bill.txt"])
    assert args.file.name == "bill.txt"


def test_parser_model_arg():
    """Test --model argument."""
    parser = build_parser()
    args = parser.parse_args(["--model", "mistral"])
    assert args.model == "mistral"


def test_parser_base_url_arg():
    """Test --base-url argument."""
    parser = build_parser()
    args = parser.parse_args(["--base-url", "http://custom:8080/v1"])
    assert args.base_url == "http://custom:8080/v1"


def test_parser_timeout_arg():
    """Test --timeout argument."""
    parser = build_parser()
    args = parser.parse_args(["--timeout", "30"])
    assert args.timeout == 30.0


def test_read_input_from_file(tmp_path):
    """Test reading input from file."""
    bill_file = tmp_path / "bill.txt"
    bill_file.write_text("Test bill content")

    class Args:
        file = bill_file
        bill = None

    result = read_input(Args())
    assert result == "Test bill content"


def test_read_input_from_arg():
    """Test reading input from positional argument."""

    class Args:
        file = None
        bill = "Direct bill text"

    result = read_input(Args())
    assert result == "Direct bill text"


def test_read_input_from_stdin(monkeypatch):
    """Test reading input from stdin."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(sys.stdin, "read", lambda: "Stdin bill")

    class Args:
        file = None
        bill = None

    result = read_input(Args())
    assert result == "Stdin bill"


def test_read_input_no_input(monkeypatch):
    """Test error when no input provided."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)

    class Args:
        file = None
        bill = None

    with pytest.raises(SystemExit) as exc_info:
        read_input(Args())
    assert exc_info.value.code != 0


@pytest.mark.asyncio
async def test_main_async_success(monkeypatch, capsys):
    """Test successful main_async execution."""

    async def mock_decode(*args, **kwargs):
        return "DISCLAIMER\n\nExplanation\n\nDISCLAIMER"

    monkeypatch.setattr("medical_bill_decoder.cli.decode_bill", mock_decode)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Test bill")
        f.flush()
        args = build_parser().parse_args(["--file", f.name])

    exit_code = await main_async(args)
    assert exit_code == 0

    captured = capsys.readouterr()
    assert "DISCLAIMER" in captured.out
    assert "Explanation" in captured.out


@pytest.mark.asyncio
async def test_main_async_decoder_error(monkeypatch, capsys):
    """Test main_async handles DecoderError."""

    async def mock_decode(*args, **kwargs):
        raise DecoderError("API connection failed")

    monkeypatch.setattr("medical_bill_decoder.cli.decode_bill", mock_decode)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Test bill")
        f.flush()
        args = build_parser().parse_args(["--file", f.name])

    exit_code = await main_async(args)
    assert exit_code == 1

    captured = capsys.readouterr()
    assert "Error: API connection failed" in captured.err


@pytest.mark.asyncio
async def test_main_async_keyboard_interrupt(monkeypatch):
    """Test main_async handles KeyboardInterrupt."""

    async def mock_decode(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr("medical_bill_decoder.cli.decode_bill", mock_decode)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Test bill")
        f.flush()
        args = build_parser().parse_args(["--file", f.name])

    exit_code = await main_async(args)
    assert exit_code == 130


@pytest.mark.asyncio
async def test_main_async_passes_args_to_decoder(monkeypatch):
    """Test main_async passes CLI args to decode_bill."""
    captured_kwargs: dict = {}

    async def mock_decode(bill_text: str, client=None, **kwargs):
        captured_kwargs.update(kwargs)
        return "Result"

    monkeypatch.setattr("medical_bill_decoder.cli.decode_bill", mock_decode)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Test bill")
        f.flush()
        args = build_parser().parse_args(
            ["--file", f.name, "--model", "test-model",
             "--base-url", "http://test:8080", "--timeout", "45"]
        )

    await main_async(args)

    assert captured_kwargs["model"] == "test-model"
    assert captured_kwargs["base_url"] == "http://test:8080"
    assert captured_kwargs["timeout"] == 45.0