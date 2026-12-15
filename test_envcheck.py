"""Unit tests for envcheck."""

import tempfile
import unittest
from pathlib import Path

from envcheck import parse_env_file, validate


class TestEnvCheck(unittest.TestCase):
    def _write(self, directory: Path, name: str, content: str) -> Path:
        path = directory / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_valid_env_matches_example(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            example = self._write(d, ".env.example", "APP_ENV=development\nPORT=8000\n")
            env = self._write(d, ".env", "APP_ENV=production\nPORT=3000\n")
            report = validate(env, example)
            self.assertTrue(report["ok"])
            self.assertEqual(report["missing"], [])
            self.assertEqual(report["empty"], [])

    def test_detects_missing_and_empty_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            example = self._write(d, ".env.example", "DATABASE_URL=\nAPI_KEY=\n")
            env = self._write(d, ".env", "DATABASE_URL=\n")
            report = validate(env, example)
            self.assertFalse(report["ok"])
            self.assertEqual(report["missing"], ["API_KEY"])
            self.assertEqual(report["empty"], ["DATABASE_URL"])

    def test_detects_duplicates_and_invalid_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            env = self._write(d, ".env", "FOO=1\nFOO=2\nNOT_A_VALID_LINE\n")
            parsed = parse_env_file(env)
            self.assertEqual(parsed.duplicates, [("FOO", 2)])
            self.assertEqual(len(parsed.invalid_lines), 1)

    def test_secret_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            env = self._write(d, ".env", "AWS_KEY=AKIA1234567890ABCDEF\n")
            report = validate(env, check_secrets=True)
            self.assertFalse(report["ok"])
            self.assertEqual(report["secrets"][0]["key"], "AWS_KEY")


if __name__ == "__main__":
    unittest.main()
