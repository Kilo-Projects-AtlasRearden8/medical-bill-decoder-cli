"""Command-line interface for the medical bill decoder."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from medical_bill_decoder.client import DecoderError
from medical_bill_decoder.decoder import decode_bill


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="medical-bill-decoder",
        description=(
            "Explain medical bill line items in plain English. "
            "Education only — never medical advice."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  medical-bill-decoder --file bill.txt
  cat bill.txt | medical-bill-decoder
  medical-bill-decoder --file bill.txt --model mistral --base-url http://localhost:11434/v1

Environment variables:
  MEDICAL_BILL_BASE_URL  API endpoint (default: http://localhost:11434/v1)
  MEDICAL_BILL_MODEL     Model name (default: llama3.2)
  MEDICAL_BILL_TIMEOUT   Request timeout in seconds (default: 60)
  MEDICAL_BILL_API_KEY   API key (if required by endpoint)
        """,
    )

    parser.add_argument(
        "bill",
        nargs="?",
        help="Bill text (if not using --file or stdin)",
    )
    parser.add_argument(
        "-f",
        "--file",
        type=Path,
        help="Read bill from file",
    )
    parser.add_argument(
        "-m",
        "--model",
        help="Model name (default: llama3.2 or MEDICAL_BILL_MODEL)",
    )
    parser.add_argument(
        "-u",
        "--base-url",
        help="API base URL (default: http://localhost:11434/v1 or MEDICAL_BILL_BASE_URL)",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=60.0,
        help="Request timeout in seconds (default: 60 or MEDICAL_BILL_TIMEOUT)",
    )
    parser.add_argument(
        "-k",
        "--api-key",
        help="API key (or set MEDICAL_BILL_API_KEY)",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )

    return parser


def read_input(args: argparse.Namespace) -> str:
    """Read bill text from file, argument, or stdin."""
    if args.file:
        try:
            return args.file.read_text(encoding="utf-8")
        except OSError as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            sys.exit(1)

    if args.bill:
        return args.bill

    # Read from stdin
    if not sys.stdin.isatty():
        return sys.stdin.read()

    # No input provided
    parser = build_parser()
    parser.print_help()
    print(
        "\nError: No bill text provided. Use --file, pass text as argument, or pipe to stdin.",
        file=sys.stderr,
    )
    sys.exit(1)


async def main_async(args: argparse.Namespace) -> int:
    bill_text = read_input(args)

    try:
        result = await decode_bill(
            bill_text,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
        )
        print(result)
        return 0
    except DecoderError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        return 130


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    sys.exit(main())