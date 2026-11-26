# STATUS

## What was built

A Python CLI tool (`medical-bill-decoder`) that explains medical bill line items in plain English using a configurable OpenAI-compatible endpoint (default: Ollama at `http://localhost:11434/v1`). Education only — never medical advice.

### Project structure

```
medical-bill-decoder-cli/
├── LICENSE                              # MIT License, Copyright (c) 2026 Asdale Dynamics, LLC
├── README.md                            # Usage docs, credits Asdale Dynamics, LLC
├── pyproject.toml                       # Package config, entry point, dependencies
├── .gitignore                           # Excludes .venv, caches, build artifacts
├── medical_bill_decoder/
│   ├── __init__.py                      # Package metadata
│   ├── cli.py                           # argparse CLI (--file, --model, --base-url, --timeout, --api-key)
│   ├── client.py                        # httpx async client for OpenAI-compatible endpoints
│   ├── decoder.py                       # decode_bill() orchestrator + bill text parser
│   └── prompts.py                       # System prompt + disclaimer (education only)
└── tests/
    ├── conftest.py                      # Mock endpoint fixtures (no real API keys)
    ├── test_cli.py                      # CLI argument parsing and input handling
    ├── test_client.py                   # HTTP client success/error/connection tests
    └── test_decoder.py                  # Decoder logic and bill parsing tests
```

### Key design decisions

- **Local-first**: Defaults to Ollama at `http://localhost:11434/v1`, no API key required
- **Configurable**: Base URL, model, timeout, and API key via CLI flags or environment variables (`MEDICAL_BILL_BASE_URL`, `MEDICAL_BILL_MODEL`, `MEDICAL_BILL_TIMEOUT`, `MEDICAL_BILL_API_KEY`)
- **Education only**: System prompt explicitly forbids medical/billing/legal advice; disclaimer appears at top and bottom of every output
- **No secrets**: No API keys, credentials, or personal data anywhere in the repository
- **Tests use mock endpoint**: All tests use `unittest.mock.AsyncMock` to simulate the HTTP endpoint — no network, no keys, no Ollama required
- **MIT licensed**: Copyright (c) 2026 Asdale Dynamics, LLC; credited in README

## How to run it

### Install

```bash
cd /workspace/kilo-lab/medical-bill-decoder-cli
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

### Run against Ollama (default)

```bash
# Ollama must be running at http://localhost:11434
ollama pull llama3.2

# From a file
.venv/bin/medical-bill-decoder --file bill.txt

# From stdin
cat bill.txt | .venv/bin/medical-bill-decoder

# Or as module
.venv/bin/python -m medical_bill_decoder.cli --file bill.txt
```

### Custom endpoint

```bash
.venv/bin/medical-bill-decoder --file bill.txt \
  --model mistral \
  --base-url http://localhost:11434/v1 \
  --timeout 60
```

### Environment variables

| Variable | Default |
|----------|---------|
| `MEDICAL_BILL_BASE_URL` | `http://localhost:11434/v1` |
| `MEDICAL_BILL_MODEL` | `llama3.2` |
| `MEDICAL_BILL_TIMEOUT` | `60` |
| `MEDICAL_BILL_API_KEY` | (none) |

## Verification results

### Build

- Package installs cleanly with `pip install -e ".[dev]"`
- All Python files compile (`py_compile`)
- Entry point `medical-bill-decoder` registered and works

### Tests

```
31 passed in 0.11s
```

Test breakdown:
- `test_cli.py` (9 tests): argument parsing, input from file/arg/stdin, error handling, arg pass-through
- `test_client.py` (8 tests): client defaults, env vars, explicit args, chat success/error/connection/invalid response, context manager
- `test_decoder.py` (7 tests): decode success, disclaimer inclusion, message passing, client cleanup on error, bill parsing
- `test_client.py` (7 tests): client defaults, env vars, explicit args, chat success/error/connection/invalid response, context manager

All tests use mocked endpoints — no network calls, no API keys required.

### Lint

- `ruff check` passes with zero errors

## Known gaps

1. **No live Ollama verification**: Tests are fully mocked. Running against a real Ollama instance requires Ollama installed and a model pulled (e.g., `ollama pull llama3.2`). Not tested in this environment.

2. **No type checker**: `mypy`/`pyright` not configured or run. Type hints use `from __future__ import annotations` for Python 3.8+ compatibility.

3. **Bill parser is best-effort**: `parse_bill_text()` is a simple heuristic parser. The LLM does the actual understanding; structured parsing is a bonus, not relied upon.

4. **No `.github/workflows`**: As requested, no CI/CD workflow files were added.

5. **Single model focus**: Default model is `llama3.2`. Other OpenAI-compatible models should work but are not explicitly tested.

6. **No package published**: As requested, nothing is pushed to any remote registry or repository.