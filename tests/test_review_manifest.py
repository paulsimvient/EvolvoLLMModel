"""Inert filesystem tests: no candidate, simulation, or Docker execution."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.review_manifest import audit_manifest


class ReviewManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "evidence.txt").write_bytes(b"recorded evidence")
        self.record = {"path": "evidence.txt", "sha256": hashlib.sha256(b"recorded evidence").hexdigest()}

    def audit(self, *records):
        return audit_manifest(self.root, {"commit": "a" * 40, "files": list(records)})

    def test_match_does_not_claim_acceptance(self):
        result = self.audit(self.record)
        self.assertTrue(result["all_declared_files_match"])
        self.assertFalse(result["commit_verified"])
        self.assertFalse(result["authentication_verified"])
        self.assertFalse(result["execution_verified"])
        self.assertEqual(result["acceptance"], "not_assessed")

    def test_modified_file(self):
        (self.root / "evidence.txt").write_bytes(b"changed")
        result = self.audit(self.record)
        self.assertFalse(result["all_declared_files_match"])
        self.assertEqual(result["files"][0]["status"], "mismatch")

    def test_missing_file(self):
        (self.root / "evidence.txt").unlink()
        self.assertEqual(self.audit(self.record)["files"][0]["status"], "missing")

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.audit(self.record, self.record)

    def test_path_escape_and_noncanonical_path(self):
        for name in ("../outside", "/etc/passwd", "./evidence.txt", "dir//file", "dir\\file"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.audit(dict(self.record, path=name))

    def test_symlink(self):
        (self.root / "link").symlink_to(self.root / "evidence.txt")
        result = self.audit(dict(self.record, path="link"))
        self.assertEqual(result["files"][0]["status"], "unsafe_path")
        self.assertIsNone(result["files"][0]["sha256"])

    def test_symlink_parent(self):
        (self.root / "alias").symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.audit(dict(self.record, path="alias/evidence.txt"))["files"][0]["status"], "unsafe_path")

    def test_empty_manifest(self):
        with self.assertRaises(ValueError):
            self.audit()

    def test_bad_digest(self):
        with self.assertRaises(ValueError):
            self.audit(dict(self.record, sha256="not-a-digest"))

    def test_directory_is_not_file(self):
        (self.root / "directory").mkdir()
        self.assertEqual(self.audit(dict(self.record, path="directory"))["files"][0]["status"], "not_file")
