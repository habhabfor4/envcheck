#!/usr/bin/env python3
"""envcheck — Lightweight, zero-dependency .env file validator & linter."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SECRET_PATTERNS = [
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("GitHub Token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("OpenAI API Key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


@dataclass
class ParseResult:
    values: Dict[str, str] = field(default_factory=dict)
    duplicates: List[Tuple[str, int]] = field(default_factory=list)
    invalid_lines: List[Tuple[int, str]] = field(default_factory=list)


def parse_env_file(path: Path) -> ParseResult:
    """Parse a .env file into key/value pairs, tracking duplicates and syntax issues."""
    result = ParseResult()
    seen: set[str] = set()

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            result.invalid_lines.append((lineno, raw))
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if not KEY_RE.match(key):
            result.invalid_lines.append((lineno, raw))
            continue

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]

        if key in seen:
            result.duplicates.append((key, lineno))
        seen.add(key)
        result.values[key] = value

    return result


def scan_secrets(values: Dict[str, str]) -> List[Tuple[str, str]]:
    """Return (key, secret_type) for values matching common secret patterns."""
    findings: List[Tuple[str, str]] = []
    for key, val in values.items():
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(val):
                findings.append((key, label))
    return findings


def validate(
    env_path: Path,
    example_path: Optional[Path] = None,
    allow_empty: bool = False,
    check_secrets: bool = False,
) -> Dict[str, object]:
    """Validate an env file and optionally compare it against an example file."""
    env = parse_env_file(env_path)
    missing: List[str] = []
    extra: List[str] = []

    if example_path is not None:
        example = parse_env_file(example_path)
        missing = sorted(set(example.values) - set(env.values))
        extra = sorted(set(env.values) - set(example.values))

    empty = [] if allow_empty else sorted(k for k, v in env.values.items() if v == "")
    secrets = scan_secrets(env.values) if check_secrets else []

    ok = not (
        env.invalid_lines
        or env.duplicates
        or missing
        or empty
        or secrets
    )
    return {
        "ok": ok,
        "env_file": str(env_path),
        "example_file": str(example_path) if example_path else None,
        "total_keys": len(env.values),
        "missing": missing,
        "extra": extra,
        "empty": empty,
        "duplicates": [{"key": k, "line": ln} for k, ln in env.duplicates],
        "invalid_lines": [{"line": ln, "content": c} for ln, c in env.invalid_lines],
        "secrets": [{"key": k, "type": t} for k, t in secrets],
    }


def format_report(report: Dict[str, object]) -> str:
    """Format a validation report for terminal output."""
    lines = [f"envcheck: {report['env_file']} ({report['total_keys']} keys)"]
    if report["missing"]:
        lines.append(f"  [ERROR] Missing keys: {', '.join(report['missing'])}")
    if report["empty"]:
        lines.append(f"  [ERROR] Empty values: {', '.join(report['empty'])}")
    if report["duplicates"]:
        dups = ", ".join(f"{d['key']} (line {d['line']})" for d in report["duplicates"])
        lines.append(f"  [ERROR] Duplicate keys: {dups}")
    if report["invalid_lines"]:
        bad = ", ".join(f"line {i['line']}" for i in report["invalid_lines"])
        lines.append(f"  [ERROR] Invalid syntax: {bad}")
    if report["secrets"]:
        sec = ", ".join(f"{s['key']} ({s['type']})" for s in report["secrets"])
        lines.append(f"  [WARN]  Possible secrets detected: {sec}")
    if report["extra"]:
        lines.append(f"  [INFO]  Extra keys not in example: {', '.join(report['extra'])}")
    if report["ok"]:
        lines.append("  [OK]    All checks passed.")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Validate and lint .env files against a .env.example template.",
    )
    parser.add_argument("env_file", type=Path, help="Path to the .env file to check")
    parser.add_argument(
        "-e", "--example", type=Path, default=None, help="Path to .env.example template"
    )
    parser.add_argument(
        "--allow-empty", action="store_true", help="Do not fail on empty values"
    )
    parser.add_argument(
        "--check-secrets",
        action="store_true",
        help="Warn/fail if values match common secret token patterns",
    )
    parser.add_argument(
        "--json", dest="as_json", action="store_true", help="Output report as JSON"
    )
    args = parser.parse_args(argv)

    if not args.env_file.is_file():
        print(f"Error: file not found: {args.env_file}", file=sys.stderr)
        return 2
    if args.example is not None and not args.example.is_file():
        print(f"Error: example file not found: {args.example}", file=sys.stderr)
        return 2

    report = validate(
        env_path=args.env_file,
        example_path=args.example,
        allow_empty=args.allow_empty,
        check_secrets=args.check_secrets,
    )

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
