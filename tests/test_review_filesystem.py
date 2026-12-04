"""Actual filesystem failure conditions using inert temporary records.

Does not execute strategies, mutate operational registries, or auto-restore.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.review_registry import audit_registry


def _write_registry(root: Path, payload: bytes = b"inert administrative bytes"):
    sources = root / "sources"
    sources.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(payload).hexdigest()
    sid = sha[:16]
    (sources / f"{sid}.py").write_bytes(payload)
    data = {
        "strategies": {
            sid: {
                "strategy_id": sid,
                "sha256": sha,
                "source_path": f"sources/{sid}.py",
                "status": "candidate",
                "parent_id": None,
            }
        },
        "active_id": None,
        "history": [{"event": "register", "strategy_id": sid}],
    }
    (root / "index.json").write_text(json.dumps(data), encoding="utf-8")
    return sid, sha, data


class FilesystemFailureAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def assessment(self, findings_codes: set[str], originals_present: bool) -> dict:
        return {
            "observed_condition": sorted(findings_codes),
            "original_evidence_available": originals_present,
            "requires_human_review": bool(findings_codes),
            "recovery_performed": False,
            "automatic_restoration": False,
            "verification_limitations": [
                "Static/read-only audit of synthetic inert records only.",
                "Absence of findings is not authorization to activate a strategy.",
            ],
        }

    def test_interrupted_index_write_marker_preserved(self):
        sid, sha, data = _write_registry(self.root)
        partial = self.root / ".index-partial"
        partial.write_text('{"partial":true}', encoding="utf-8")
        before_index = (self.root / "index.json").read_bytes()
        before_src = (self.root / "sources" / f"{sid}.py").read_bytes()
        result = audit_registry(self.root)
        codes = {f["code"] for f in result["findings"]}
        self.assertIn("interrupted_index_write_possible", codes)
        self.assertFalse(result["recovery_performed"])
        self.assertFalse(result["automatic_recovery_allowed"])
        self.assertTrue(partial.exists())
        self.assertEqual(before_index, (self.root / "index.json").read_bytes())
        self.assertEqual(before_src, (self.root / "sources" / f"{sid}.py").read_bytes())
        report = self.assessment(codes, True)
        self.assertTrue(report["requires_human_review"])
        self.assertFalse(report["recovery_performed"])

    def test_malformed_index_does_not_rewrite(self):
        (self.root / "sources").mkdir()
        index = self.root / "index.json"
        index.write_text("{broken", encoding="utf-8")
        raw = index.read_bytes()
        result = audit_registry(self.root)
        self.assertIn("invalid_index_json", {f["code"] for f in result["findings"]})
        self.assertEqual(raw, index.read_bytes())
        self.assertFalse(result["recovery_performed"])

    def test_digest_mismatch_preserves_bytes(self):
        sid, sha, _ = _write_registry(self.root)
        src = self.root / "sources" / f"{sid}.py"
        original = src.read_bytes()
        src.write_bytes(b"tampered inert content")
        result = audit_registry(self.root)
        self.assertIn("source_digest_mismatch", {f["code"] for f in result["findings"]})
        self.assertEqual(src.read_bytes(), b"tampered inert content")
        self.assertNotEqual(src.read_bytes(), original)
        self.assertFalse(result["recovery_performed"])

    def test_orphan_source_not_deleted(self):
        _write_registry(self.root)
        orphan = self.root / "sources" / "orphan.py"
        orphan.write_bytes(b"orphan inert")
        result = audit_registry(self.root)
        self.assertIn("unregistered_source_entry", {f["code"] for f in result["findings"]})
        self.assertTrue(orphan.exists())
        self.assertEqual(result["recovery_disposition"], "manual_review_required")

    def test_duplicate_strategy_key_invalid_json(self):
        (self.root / "sources").mkdir()
        # Duplicate keys are rejected by unique_object hook.
        (self.root / "index.json").write_text(
            '{"active_id":null,"strategies":{},"history":[],"active_id":"x"}',
            encoding="utf-8",
        )
        result = audit_registry(self.root)
        self.assertIn("invalid_index_json", {f["code"] for f in result["findings"]})

    def test_invalid_parent_reference(self):
        sid, sha, data = _write_registry(self.root)
        data["strategies"][sid]["parent_id"] = "deadbeefdeadbeef"
        (self.root / "index.json").write_text(json.dumps(data), encoding="utf-8")
        result = audit_registry(self.root)
        self.assertIn("invalid_parent", {f["code"] for f in result["findings"]})
        self.assertFalse(result["authorization_verified"])
