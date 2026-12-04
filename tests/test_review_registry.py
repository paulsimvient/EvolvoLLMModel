"""Inert administrative files only; no simulation or generated-code execution."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.review_registry import audit_registry


class RegistryAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "sources").mkdir()
        payload = b"inert record bytes"
        sha = hashlib.sha256(payload).hexdigest()
        self.sid = sha[:16]
        self.source = self.root / "sources" / (self.sid + ".py")
        self.source.write_bytes(payload)
        self.record = {"strategy_id": self.sid, "sha256": sha,
                       "source_path": "sources/" + self.source.name,
                       "status": "candidate", "parent_id": None}
        self.data = {"strategies": {self.sid: self.record}, "active_id": None,
                     "history": [{"event": "register", "strategy_id": self.sid}]}
        self.index = self.root / "index.json"
        self.save()

    def save(self):
        self.index.write_text(json.dumps(self.data), encoding="utf-8")

    def codes(self):
        return {f["code"] for f in audit_registry(self.root)["findings"]}

    def test_clean_is_read_only_and_not_authorization(self):
        before = self.index.read_bytes(), self.source.read_bytes()
        result = audit_registry(self.root)
        self.assertTrue(result["consistent"])
        self.assertFalse(result["authorization_verified"])
        self.assertFalse(result["execution_verified"])
        self.assertFalse(result["recovery_performed"])
        self.assertEqual(before, (self.index.read_bytes(), self.source.read_bytes()))

    def test_tampering(self):
        self.source.write_bytes(b"modified")
        self.assertIn("source_digest_mismatch", self.codes())

    def test_missing_source(self):
        self.source.unlink()
        self.assertIn("missing_or_unsafe_source", self.codes())

    def test_orphan_and_interrupted_write(self):
        orphan = self.root / "sources" / "orphan.py"
        partial = self.root / ".index-partial"
        orphan.write_bytes(b"orphan")
        partial.write_bytes(b"partial")
        self.assertEqual(self.codes(), {"unregistered_source_entry", "interrupted_index_write_possible"})
        self.assertTrue(orphan.exists() and partial.exists())

    def test_invalid_parent_and_history(self):
        self.record["parent_id"] = "missing"
        self.data["history"].append({"event": "accept", "strategy_id": "missing"})
        self.save()
        self.assertEqual(self.codes(), {"invalid_parent", "invalid_history_entry"})

    def test_active_requires_accepted_status(self):
        self.data["active_id"] = self.sid
        self.save()
        self.assertIn("invalid_active_reference", self.codes())

    def test_legacy_active_metadata(self):
        self.data["active_id"] = self.sid
        self.record["status"] = "accepted"
        self.save()
        self.assertIn("unverified_active_metadata", self.codes())

    def test_absolute_reference_not_followed(self):
        self.record["source_path"] = "/nonexistent/file"
        self.save()
        self.assertEqual(self.codes(), {"nonportable_source_reference"})

    def test_duplicate_json_keys(self):
        self.index.write_text('{"active_id":null,"active_id":null}')
        self.assertEqual(self.codes(), {"invalid_index_json"})

    def test_symlink_source(self):
        self.source.unlink()
        self.source.symlink_to(self.index)
        self.assertEqual(self.codes(), {"missing_or_unsafe_source"})

    def test_invalid_structure(self):
        self.index.write_text("[]")
        self.assertEqual(self.codes(), {"invalid_index_structure"})

    def test_recovery_disposition_is_not_authorization(self):
        result = audit_registry(self.root)
        self.assertEqual(result["recovery_disposition"], "no_detected_defects")
        self.assertFalse(result["automatic_recovery_allowed"])
        self.source.unlink()
        result = audit_registry(self.root)
        self.assertEqual(result["recovery_disposition"], "manual_review_required")
        self.assertTrue(result["preserve_original_records"])
        self.assertFalse(result["recovery_performed"])
        self.assertFalse(self.source.exists())

    def test_ancestry_cycle(self):
        payload = b"second inert record"
        sha = hashlib.sha256(payload).hexdigest()
        sid = sha[:16]
        name = sid + ".py"
        (self.root / "sources" / name).write_bytes(payload)
        self.data["strategies"][sid] = {
            "strategy_id": sid, "sha256": sha, "source_path": "sources/" + name,
            "status": "candidate", "parent_id": self.sid,
        }
        self.record["parent_id"] = sid
        self.save()
        self.assertIn("ancestry_cycle", self.codes())
