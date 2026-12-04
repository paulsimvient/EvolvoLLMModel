"""Shared helpers for read-only administrative audit tools (stdlib only)."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
STRATEGY_ID_RE = re.compile(r"^[0-9a-f]{16}$")

# Evidence classes (compatible with review records; not collapsed to PASS)
SOURCE_INSPECTED = "SOURCE_INSPECTED"
CONTENT_VERIFIED = "CONTENT_VERIFIED"
TEST_EXECUTED = "TEST_EXECUTED"
TEST_PASSED = "TEST_PASSED"
TEST_FAILED = "TEST_FAILED"
TEST_SKIPPED = "TEST_SKIPPED"
NOT_RUN = "NOT_RUN"
CI_CONFIRMED = "CI_CONFIRMED"
SIGNATURE_VERIFIED = "SIGNATURE_VERIFIED"
AUTHENTICATION_OUTSTANDING = "AUTHENTICATION_OUTSTANDING"
ACCEPTANCE_WITHHELD = "ACCEPTANCE_WITHHELD"

# Content outcome vocabulary for file/registry audits
STATUS_MATCH = "match"
STATUS_MISSING = "missing"
STATUS_MISMATCH = "mismatch"  # modified content
STATUS_INVALID_METADATA = "invalid_metadata"
STATUS_UNSAFE_PATH = "unsafe_path"
STATUS_NOT_FILE = "not_file"
STATUS_UNREADABLE = "unreadable"


def unique_object(pairs):
    result: dict[Any, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def load_json_object(path: Path) -> dict:
    """Load a JSON object; refuse duplicate keys and non-objects."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise ValueError(f"unreadable: {exc}") from exc
    try:
        data = json.loads(text, object_pairs_hook=unique_object)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid_json: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("json_root_must_be_object")
    return data


def require_commit_id(value: Any) -> str:
    text = str(value or "")
    if not COMMIT_RE.fullmatch(text):
        raise ValueError("manifest requires a full Git commit ID")
    return text


def require_digest(value: Any) -> str:
    if not isinstance(value, str) or not DIGEST_RE.fullmatch(value):
        raise ValueError("invalid digest")
    return value


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def audit_failure(
    *,
    tool: str,
    error_class: str,
    error: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Machine-readable failure; never reports success or authorization."""
    body: dict[str, Any] = {
        "ok": False,
        "tool": tool,
        "error_class": error_class,
        "error": error,
        "all_declared_files_match": False,
        "consistent": False,
        "authentication_verified": False,
        "execution_verified": False,
        "authorization_verified": False,
        "acceptance": "not_assessed",
        "evidence_class": AUTHENTICATION_OUTSTANDING
        if error_class == "authentication_not_established"
        else ACCEPTANCE_WITHHELD,
    }
    if extra:
        body.update(extra)
    return body


def base_denials() -> dict[str, Any]:
    return {
        "authentication_verified": False,
        "execution_verified": False,
        "authorization_verified": False,
        "acceptance": "not_assessed",
        "evidence_class_note": (
            "Content match is CONTENT_VERIFIED only when digests match; "
            "never SIGNATURE_VERIFIED or authorization."
        ),
    }
