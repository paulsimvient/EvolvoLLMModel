"""Read-only content verification for administrative review records."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path, PurePosixPath

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.review_common import (  # noqa: E402
    STATUS_MATCH,
    STATUS_MISSING,
    STATUS_MISMATCH,
    STATUS_NOT_FILE,
    STATUS_UNREADABLE,
    STATUS_UNSAFE_PATH,
    audit_failure,
    base_denials,
    file_sha256,
    load_json_object,
    require_commit_id,
    require_digest,
)


def audit_manifest(root: Path, manifest: dict) -> dict:
    """Check declared files only; a matching digest is not authentication."""
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("review root must be a directory")
    commit = require_commit_id(manifest.get("commit"))
    records = manifest.get("files")
    if not isinstance(records, list) or not records:
        raise ValueError("manifest requires nonempty file records")
    seen: set[str] = set()
    results = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("invalid file record")
        name, expected_raw = record.get("path"), record.get("sha256")
        if not isinstance(name, str) or not isinstance(expected_raw, str):
            raise ValueError("file record requires path and sha256 strings")
        expected = require_digest(expected_raw)
        path = PurePosixPath(name)
        if (
            not path.parts
            or path.is_absolute()
            or ".." in path.parts
            or "\\" in name
            or path.as_posix() != name
        ):
            raise ValueError("invalid path or digest")
        if name in seen:
            raise ValueError("duplicate manifest path")
        seen.add(name)
        target = root
        status = STATUS_MATCH
        actual = None
        for part in path.parts:
            target = target / part
            if target.is_symlink():
                status = STATUS_UNSAFE_PATH
                break
        if status == STATUS_MATCH:
            if not target.exists():
                status = STATUS_MISSING
            elif not target.is_file():
                status = STATUS_NOT_FILE
            else:
                try:
                    actual = file_sha256(target)
                except OSError:
                    status = STATUS_UNREADABLE
                    actual = None
                else:
                    if actual != expected:
                        status = STATUS_MISMATCH
        results.append(
            {
                "path": name,
                "status": status,
                "sha256": actual,
                "expected_sha256": expected,
            }
        )
    return {
        "ok": True,
        "declared_commit": commit,
        "method": "declared_file_content_check",
        "files": results,
        "all_declared_files_match": all(r["status"] == STATUS_MATCH for r in results),
        "commit_verified": False,
        **base_denials(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        manifest = load_json_object(args.manifest)
        result = audit_manifest(args.root, manifest)
    except FileNotFoundError as exc:
        result = audit_failure(
            tool="review_manifest",
            error_class="missing_content",
            error=str(exc),
        )
        print(json.dumps(result, indent=2))
        return 2
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        cls = "invalid_metadata"
        msg = str(exc)
        if "unreadable" in msg:
            cls = "unreadable_content"
        elif "duplicate" in msg or "invalid path" in msg:
            cls = "unsafe_or_unsupported_reference"
        result = audit_failure(
            tool="review_manifest",
            error_class=cls,
            error=msg,
        )
        print(json.dumps(result, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["all_declared_files_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
