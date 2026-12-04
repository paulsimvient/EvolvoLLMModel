"""Read-only consistency audit of a static registry; never imports stored source."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.review_common import (  # noqa: E402
    STRATEGY_ID_RE,
    audit_failure,
    base_denials,
    file_sha256,
    require_digest,
    unique_object,
)


def audit_registry(root: Path) -> dict:
    root = root.resolve(strict=True)
    findings: list[dict] = []

    def flag(code: str, subject: str) -> None:
        findings.append({"code": code, "subject": subject})

    def report() -> dict:
        # Disposition for human review only — never restore/activate/execute.
        disposition = "manual_review_required" if findings else "no_detected_defects"
        body = {
            "ok": True,
            "recovery_disposition": disposition,
            "automatic_recovery_allowed": False,
            "preserve_original_records": True,
            "method": "static_registry_audit",
            "findings": findings,
            "consistent": not findings,
            "recovery_performed": False,
            **base_denials(),
        }
        return body

    index, sources = root / "index.json", root / "sources"
    if index.is_symlink() or not index.is_file():
        flag("invalid_index_path", "index.json")
        return report()
    if sources.is_symlink() or not sources.is_dir():
        flag("invalid_sources_path", "sources")
        return report()
    try:
        text = index.read_text(encoding="utf-8")
        data = json.loads(text, object_pairs_hook=unique_object)
    except (OSError, UnicodeError, ValueError):
        flag("invalid_index_json", "index.json")
        return report()
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("strategies"), dict)
        or not isinstance(data.get("history"), list)
        or "active_id" not in data
    ):
        flag("invalid_index_structure", "index.json")
        return report()
    records = data["strategies"]
    expected: set[str] = set()
    parents: dict[str, str] = {}
    for sid, record in sorted(records.items()):
        if not STRATEGY_ID_RE.fullmatch(sid) or not isinstance(record, dict):
            flag("invalid_record", sid)
            continue
        name = sid + ".py"
        expected.add(name)
        digest = record.get("sha256")
        try:
            digest_ok = isinstance(digest, str) and require_digest(digest) == digest
        except ValueError:
            digest_ok = False
        if (
            not digest_ok
            or digest[:16] != sid
            or record.get("strategy_id") != sid
        ):
            flag("invalid_identity", sid)
        if record.get("source_path") != "sources/" + name:
            flag("nonportable_source_reference", sid)
        if record.get("status") not in (
            "candidate",
            "accepted",
            "rejected",
            "rolled_back",
        ):
            flag("invalid_status", sid)
        parent = record.get("parent_id")
        if parent is not None and (
            not isinstance(parent, str) or parent not in records or parent == sid
        ):
            flag("invalid_parent", sid)
        elif parent is not None:
            parents[sid] = parent
        target = sources / name
        if target.is_symlink() or not target.is_file():
            flag("missing_or_unsafe_source", sid)
        else:
            try:
                actual = file_sha256(target)
            except OSError:
                flag("unreadable_source", sid)
            else:
                if actual != digest:
                    flag("source_digest_mismatch", sid)
    visited: set[str] = set()
    for sid in sorted(parents):
        chain: set[str] = set()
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
        if (
            not isinstance(sid, str)
            or sid not in records
            or event.get("event")
            not in ("register", "accept", "reject", "rollback")
        ):
            flag("invalid_history_entry", str(number))
    return report()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        result = audit_registry(args.root)
    except FileNotFoundError as exc:
        result = audit_failure(
            tool="review_registry",
            error_class="missing_content",
            error=str(exc),
        )
        print(json.dumps(result, indent=2))
        return 2
    except (ValueError, OSError) as exc:
        result = audit_failure(
            tool="review_registry",
            error_class="invalid_metadata",
            error=str(exc),
        )
        print(json.dumps(result, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
