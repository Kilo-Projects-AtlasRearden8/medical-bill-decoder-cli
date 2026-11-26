"""Core decoding logic for medical bills."""

from __future__ import annotations

from medical_bill_decoder.client import OpenAICompatibleClient
from medical_bill_decoder.prompts import DISCLAIMER, SYSTEM_PROMPT


async def decode_bill(
    bill_text: str,
    client: OpenAICompatibleClient | None = None,
    base_url: str | None = None,
    model: str | None = None,
    timeout: float | None = None,
) -> str:
    """
    Decode a medical bill into plain English explanations.

    Args:
        bill_text: The raw bill text to explain
        client: Optional pre-configured client
        base_url: API base URL (if not using client)
        model: Model name (if not using client)
        timeout: Request timeout in seconds (if not using client)

    Returns:
        Plain English explanation of the bill line items

    Raises:
        DecoderError: If the API request fails
    """
    if client is None:
        client = OpenAICompatibleClient(
            base_url=base_url,
            model=model,
            timeout=timeout,
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Please explain this medical bill:\n\n{bill_text}"},
    ]

    try:
        explanation = await client.chat(messages)
        return f"{DISCLAIMER}\n\n{explanation}\n\n{DISCLAIMER}"
    finally:
        await client.close()


def parse_bill_text(text: str) -> list[dict[str, str]]:
    """
    Parse bill text into structured line items (best effort).

    This is a simple parser for common bill formats. The LLM does
    the real understanding; this just helps with structured output
    if needed.
    """
    lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
    items: list[dict[str, str]] = []

    for line in lines:
        parts = line.split()
        if len(parts) >= 3:
            # Try to find a CPT code (5 digits) and a dollar amount
            code: str | None = None
            charge: str | None = None
            desc_parts: list[str] = []

            for part in parts:
                if part.isdigit() and len(part) == 5:
                    code = part
                elif part.startswith("$"):
                    charge = part
                else:
                    desc_parts.append(part)

            if code or charge:
                items.append(
                    {
                        "code": code or "",
                        "description": " ".join(desc_parts),
                        "charge": charge or "",
                    }
                )

    return items