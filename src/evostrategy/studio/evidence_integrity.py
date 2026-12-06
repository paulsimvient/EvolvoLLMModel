"""Integrity primitives for independent numerical experiment artifacts."""
from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
EVIDENCE_SCHEMA = "evo_evidence_v1"


class ArtifactError(ValueError):
    """Invalid identity, schema, or content integrity."""


def artifact_path(root: Path, identity: str) -> Path:
    if not isinstance(identity, str) or not ID.fullmatch(identity):
        raise ArtifactError("invalid artifact identity")
    path = root / (identity + ".json")
    if path.is_symlink() or path.resolve().parent != root.resolve():
        raise ArtifactError("artifact outside approved directory")
    return path


def canonical_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def content_hash(record: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(
        {k: v for k, v in record.items() if k != "content_sha256"}
    )).hexdigest()


def validate_json(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ArtifactError("nonfinite numerical value")
    if isinstance(value, dict):
        for child in value.values():
            validate_json(child)
    elif isinstance(value, list):
        for child in value:
            validate_json(child)


def atomic_record(root: Path, identity: str, record: dict[str, Any],
                  *, replace: bool = False) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    path = artifact_path(root, identity)
    sealed = dict(record)
    sealed["content_sha256"] = content_hash(sealed)
    payload = canonical_bytes(sealed)
    fd, temp = tempfile.mkstemp(prefix=".pending-", dir=root)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temp, path)
        else:
            # Exclusive publication; existing evidence is never overwritten.
            os.link(temp, path)
        if hasattr(os, "O_DIRECTORY"):
            dfd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
    finally:
        Path(temp).unlink(missing_ok=True)
    return sealed


def read_record(root: Path, identity: str, identity_key: str) -> dict[str, Any] | None:
    path = artifact_path(root, identity)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get(identity_key) != identity:
            raise ArtifactError("record identity mismatch")
        validate_json(data)
        if data.get("content_sha256") is not None and data["content_sha256"] != content_hash(data):
            raise ArtifactError("content hash mismatch")
        if data.get("evidence_schema") == EVIDENCE_SCHEMA and not data.get("content_sha256"):
            raise ArtifactError("missing content hash")
        return data
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        raise ArtifactError(f"malformed artifact: {exc}") from exc


def provenance(root: Path) -> dict[str, Any]:
    def git(*args: str) -> str | None:
        try:
            return subprocess.check_output(["git", *args], cwd=root, text=True,
                stderr=subprocess.DEVNULL, timeout=5).strip()
        except (OSError, subprocess.SubprocessError):
            return None
    status = git("status", "--porcelain", "--untracked-files=normal")
    return {"source_revision": git("rev-parse", "HEAD"),
            "working_tree_clean": None if status is None else not bool(status),
            "python": platform.python_version(), "platform": platform.system(),
            "machine": platform.machine(),
            "hash_scope": "canonical JSON excluding content_sha256; integrity, not authenticity"}


def validate_population(pop: Any, energies: Any, bounds: list) -> None:
    import numpy as np
    if pop is None or energies is None:
        return
    if pop.ndim != 2 or pop.shape[1] != len(bounds) or energies.ndim != 1 or len(pop) != len(energies) or not len(pop):
        raise ArtifactError("population/energy dimensions disagree")
    if not np.isfinite(pop).all() or not np.isfinite(energies).all():
        raise ArtifactError("nonfinite population")
    for col, (lo, hi) in enumerate(bounds):
        if np.any(pop[:, col] < lo - 1e-12) or np.any(pop[:, col] > hi + 1e-12):
            raise ArtifactError("candidate outside objective bounds")


def validate_experiment(record: dict[str, Any]) -> None:
    """Strict validation for new evidence; legacy format is read without rewriting."""
    validate_json(record)
    if record.get("evidence_schema") != EVIDENCE_SCHEMA:
        if record.get("evidence_schema") is not None:
            raise ArtifactError("unknown evidence schema")
        # Prevent silent integrity downgrade: population-bearing records without
        # evidence_schema must not be treated as legacy best-only artifacts.
        looks_modern = (
            record.get("schema_version") == "evo_population_v2"
            or record.get("terminal_population") is not None
            or any(
                isinstance(g, dict) and g.get("population")
                for g in (record.get("generation_records") or [])
            )
        )
        if looks_modern:
            raise ArtifactError(
                "population-bearing experiment missing evidence_schema; "
                "refusing silent legacy downgrade"
            )
        return
    required = ("experiment_id", "schema_version", "objective_id", "bounds", "seed",
                "solver", "dependencies", "provenance", "generation_records", "result",
                "termination", "terminal_population", "timing")
    if any(k not in record for k in required):
        raise ArtifactError("incomplete experiment schema")
    if record["schema_version"] != "evo_population_v2":
        raise ArtifactError("unsupported population schema")
    if record["objective_id"] != "fm_sin_cos_quad_v1" or record["bounds"] not in ([[-5,5],[-5,5]], [(-5,5),(-5,5)]):
        raise ArtifactError("unknown objective configuration")
    if not isinstance(record["generation_records"], list):
        raise ArtifactError("invalid generation records")
    prior_nit, prior_nfev = 0, 0
    for seq, gen in enumerate(record["generation_records"], 1):
        if not isinstance(gen, dict) or gen.get("callback_sequence") != seq:
            raise ArtifactError("invalid callback sequence")
        nit, nfev = gen.get("native_iteration"), gen.get("nfev")
        if nit is not None:
            if type(nit) is not int or nit <= prior_nit:
                raise ArtifactError("invalid native iteration")
            prior_nit = nit
        if nfev is not None:
            if type(nfev) is not int or nfev < prior_nfev:
                raise ArtifactError("invalid evaluation count")
            prior_nfev = nfev
        _validate_candidates(gen.get("population"), nit)
    _validate_candidates(record["terminal_population"], record.get("nit_solver"))
    result = record["result"]
    if not isinstance(result, dict) or any(k not in result for k in ("x", "y", "value", "nfev")):
        raise ArtifactError("missing terminal result")
    if type(result["nfev"]) is not int or result["nfev"] < prior_nfev:
        raise ArtifactError("terminal evaluation count inconsistent")
    for key in ("x", "y", "value"):
        if type(result[key]) not in (int, float) or not math.isfinite(result[key]):
            raise ArtifactError("invalid terminal result")
    if not (-5 <= result["x"] <= 5 and -5 <= result["y"] <= 5):
        raise ArtifactError("terminal result outside bounds")


def _validate_candidates(candidates: Any, nit: int | None) -> None:
    if candidates is None:
        return
    if not isinstance(candidates, list) or not candidates:
        raise ArtifactError("invalid candidate list")
    ids = set()
    for c in candidates:
        if not isinstance(c, dict) or c.get("native_iteration") != nit:
            raise ArtifactError("candidate iteration mismatch")
        cid = c.get("candidate_id")
        if not isinstance(cid, str) or cid in ids:
            raise ArtifactError("invalid candidate identity")
        ids.add(cid)
        for key in ("x", "y", "objective"):
            if type(c.get(key)) not in (int, float) or not math.isfinite(c[key]):
                raise ArtifactError("invalid candidate value")
        if not (-5-1e-12 <= c["x"] <= 5+1e-12 and -5-1e-12 <= c["y"] <= 5+1e-12):
            raise ArtifactError("candidate outside bounds")
