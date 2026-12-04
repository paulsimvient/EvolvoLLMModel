"""Read-only content verification for administrative review records."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath


def audit_manifest(root: Path, manifest: dict) -> dict:
    """Check declared files only; a matching digest is not authentication."""
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("review root must be a directory")
    if not isinstance(manifest, dict) or not re.fullmatch(
        r"[0-9a-f]{40}", str(manifest.get("commit", ""))
    ):
        raise ValueError("manifest requires a full Git commit ID")
    records = manifest.get("files")
    if not isinstance(records, list) or not records:
        raise ValueError("manifest requires nonempty file records")
    seen = set()
    results = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("invalid file record")
        name, expected = record.get("path"), record.get("sha256")
        if not isinstance(name, str) or not isinstance(expected, str):
            raise ValueError("file record requires path and sha256 strings")
        path = PurePosixPath(name)
        if (not path.parts or path.is_absolute() or ".." in path.parts
                or "\\" in name or path.as_posix() != name
                or not re.fullmatch(r"[0-9a-f]{64}", expected)):
            raise ValueError("invalid path or digest")
        if name in seen:
            raise ValueError("duplicate manifest path")
        seen.add(name)
        target = root
        status = "match"
        actual = None
        for part in path.parts:
            target = target / part
            if target.is_symlink():
                status = "unsafe_path"
                break
        if status == "match":
            if not target.exists():
                status = "missing"
            elif not target.is_file():
                status = "not_file"
            else:
                with target.open("rb") as stream:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
                if actual != expected:
                    status = "mismatch"
        results.append({"path": name, "status": status, "sha256": actual})
    return {
        "declared_commit": manifest["commit"],
        "method": "declared_file_content_check",
        "files": results,
        "all_declared_files_match": all(r["status"] == "match" for r in results),
        "commit_verified": False,
        "authentication_verified": False,
        "execution_verified": False,
        "acceptance": "not_assessed",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    result = audit_manifest(args.root, json.loads(args.manifest.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))
    return 0 if result["all_declared_files_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
