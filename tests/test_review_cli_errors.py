"""Malformed administrative inputs must not be reported as successful audits."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ManifestCliErrorTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "review_manifest.py"), *args],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
            check=False,
        )

    def test_malformed_manifest_json_is_machine_readable_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.txt").write_text("a", encoding="utf-8")
            bad = root / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            proc = self.run_cli(str(root), str(bad))
            self.assertNotEqual(proc.returncode, 0)
            payload = json.loads(proc.stdout)
            self.assertFalse(payload["ok"])
            self.assertFalse(payload["all_declared_files_match"])
            self.assertEqual(payload["acceptance"], "not_assessed")
            self.assertFalse(payload["authentication_verified"])
            self.assertIn(payload["error_class"], {"invalid_metadata", "unreadable_content"})

    def test_missing_manifest_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proc = self.run_cli(str(root), str(root / "missing.json"))
            self.assertEqual(proc.returncode, 2)
            payload = json.loads(proc.stdout)
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["error_class"], "missing_content")


class RegistryCliErrorTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "review_registry.py"), *args],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
            check=False,
        )

    def test_missing_registry_root(self):
        proc = self.run_cli("/nonexistent/registry/path/for/review")
        self.assertNotEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["consistent"])
        self.assertFalse(payload["authorization_verified"])
