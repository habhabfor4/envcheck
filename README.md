# envcheck

A lightweight, zero-dependency Python CLI tool to validate and lint `.env` files against a `.env.example` template.

## Features

- **Template comparison**: Catches missing keys and flags extra keys compared to `.env.example`.
- **Syntax & duplicate checks**: Detects malformed lines and duplicate variable definitions.
- **Empty value detection**: Ensures required variables aren't left blank (optional `--allow-empty`).
- **Secret pattern scanning**: Optional `--check-secrets` flag to catch accidentally committed API keys or private keys.
- **CI-friendly output**: Clean terminal summary or `--json` output with standard exit codes (`0` pass, `1` issues found, `2` file error).

## Usage

```bash
# Validate .env against .env.example
python3 envcheck.py .env --example .env.example

# Also scan for common secret patterns and output JSON
python3 envcheck.py .env --example .env.example --check-secrets --json
```

Or install locally as a CLI command:

```bash
pip install .
envcheck .env -e .env.example
```

## Running Tests

```bash
python3 -m unittest -v
```

## License

MIT
