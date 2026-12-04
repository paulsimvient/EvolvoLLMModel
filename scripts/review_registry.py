"""Read-only consistency audit of a static registry; never imports stored source."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def audit_registry(root: Path) -> dict:
    root = root.resolve(strict=True)
    findings = []

    def flag(code, subject):
        findings.append({"code": code, "subject": subject})

    def report():
        # This is a disposition for a human review, never an instruction to
        # restore, activate, rewrite, or execute a stored record.
        disposition = "manual_review_required" if findings else "no_detected_defects"
        return {"recovery_disposition": disposition,
                "automatic_recovery_allowed": False,
                "preserve_original_records": True,"method": "static_registry_audit", "findings": findings,
                "consistent": not findings, "authorization_verified": False,
                "execution_verified": False, "recovery_performed": False}

    index, sources = root / "index.json", root / "sources"
    if index.is_symlink() or not index.is_file():
        flag("invalid_index_path", "index.json")
        return report()
    if sources.is_symlink() or not sources.is_dir():
        flag("invalid_sources_path", "sources")
        return report()
    try:
        data = json.loads(index.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, UnicodeError, ValueError):
        flag("invalid_index_json", "index.json")
        return report()
    if not isinstance(data, dict) or not isinstance(data.get("strategies"), dict) or not isinstance(data.get("history"), list) or "active_id" not in data:
        flag("invalid_index_structure", "index.json")
        return report()
    records = data["strategies"]
    expected = set()
    parents = {}
    for sid, record in sorted(records.items()):
        if not re.fullmatch(r"[0-9a-f]{16}", sid) or not isinstance(record, dict):
            flag("invalid_record", sid)
            continue
        name = sid + ".py"
        expected.add(name)
        digest = record.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest) or digest[:16] != sid or record.get("strategy_id") != sid:
            flag("invalid_identity", sid)
        if record.get("source_path") != "sources/" + name:
            flag("nonportable_source_reference", sid)
        if record.get("status") not in ("candidate", "accepted", "rejected", "rolled_back"):
            flag("invalid_status", sid)
        parent = record.get("parent_id")
        if parent is not None and (not isinstance(parent, str) or parent not in records or parent == sid):
            flag("invalid_parent", sid)
        elif parent is not None:
            parents[sid] = parent
        target = sources / name
        if target.is_symlink() or not target.is_file():
            flag("missing_or_unsafe_source", sid)
        else:
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    flag("source_digest_mismatch", sid)
    # Follow each parent chain once; report cycles without interpreting or
    # repairing lineage. Invalid references have already been reported.
    visited = set()
    for sid in sorted(parents):
        chain = set()
        node = sid
        while node in parents and node not in visited:
            if node in chain:
                flag("ancestry_cycle", node)
                break
            chain.add(node)
            node = parents[node]
        visited.update(chain)
    for entry in sorted(sources.iterdir()):
        if entry.name not in expected:
            flag("unregistered_source_entry", entry.name)
    for entry in sorted(root.glob(".index-*")):
        flag("interrupted_index_write_possible", entry.name)
    active = data["active_id"]
    if active is not None:
        record = records.get(active) if isinstance(active, str) else None
        if not isinstance(record, dict) or record.get("status") != "accepted":
            flag("invalid_active_reference", "active_id")
        elif record.get("trusted_fixture") is not True:
            flag("unverified_active_metadata", "active_id")
    for number, event in enumerate(data["history"]):
        sid = event.get("strategy_id") if isinstance(event, dict) else None
        if not isinstance(sid, str) or sid not in records or event.get("event") not in ("register", "accept", "reject", "rollback"):
            flag("invalid_history_entry", str(number))
    return report()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    result = audit_registry(parser.parse_args().root)
    print(json.dumps(result, indent=2))
    return 0 if result["consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
