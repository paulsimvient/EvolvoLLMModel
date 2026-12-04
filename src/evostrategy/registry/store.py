"""Filesystem strategy registry: register, accept, reject, rollback."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class StrategyRecord:
    strategy_id: str
    sha256: str
    status: str  # candidate | accepted | rejected | rolled_back
    source_path: str
    parent_id: str | None
    created_at: float
    metrics: dict[str, Any]
    notes: str = ""
    trusted_fixture: bool = False


class StrategyRegistry:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "sources").mkdir(exist_ok=True)
        self.index_path = self.root / "index.json"
        if not self.index_path.exists():
            self._write({"active_id": None, "history": [], "strategies": {}})

    def _read(self) -> dict[str, Any]:
        return json.loads(self.index_path.read_text())

    def _write(self, data: dict[str, Any]) -> None:
        # Single-writer registry: atomically replace the index.
        fd, name = tempfile.mkstemp(prefix=".index-", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, self.index_path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def register_candidate(
        self,
        source: str,
        *,
        parent_id: str | None = None,
        metrics: dict[str, Any] | None = None,
        notes: str = "",
        trusted_fixture: bool = False,
    ) -> StrategyRecord:
        sha = hashlib.sha256(source.encode("utf-8")).hexdigest()
        sid = sha[:16]
        data = self._read()
        if parent_id is not None and parent_id not in data["strategies"]:
            raise ValueError("Unknown parent strategy")
        if sid in data["strategies"]:
            prior = StrategyRecord(**data["strategies"][sid])
            if prior.sha256 != sha or self.get_source(sid) != source:
                raise ValueError("Stored strategy identity mismatch")
            return prior
        src_path = self.root / "sources" / f"{sid}.py"
        # Exclusive creation also refuses an existing symlink or orphaned payload.
        with src_path.open("x", encoding="utf-8") as stream:
            stream.write(source)
            stream.flush()
            os.fsync(stream.fileno())
        rec = StrategyRecord(
            strategy_id=sid,
            sha256=sha,
            status="candidate",
            source_path=f"sources/{sid}.py",
            parent_id=parent_id,
            created_at=time.time(),
            metrics=dict(metrics or {}),
            notes=notes,
            trusted_fixture=trusted_fixture,
        )
        data["strategies"][sid] = asdict(rec)
        data["history"].append({"event": "register", "strategy_id": sid, "t": rec.created_at})
        self._write(data)
        return rec

    def accept(self, strategy_id: str, *, notes: str = "") -> StrategyRecord:
        data = self._read()
        if strategy_id not in data["strategies"]:
            raise KeyError(strategy_id)
        rec = data["strategies"][strategy_id]
        # Until independent authorization is implemented, prohibit automatic
        # promotion of generated candidates. This is not an evidence gate.
        if not rec.get("trusted_fixture", False):
            raise PermissionError("Activation of untrusted strategies is blocked")
        if rec["status"] not in {"candidate", "accepted"}:
            raise ValueError("Invalid acceptance transition")
        self.get_source(strategy_id)
        prev = data.get("active_id")
        data["strategies"][strategy_id]["status"] = "accepted"
        if notes:
            data["strategies"][strategy_id]["notes"] = notes
        data["active_id"] = strategy_id
        data["history"].append(
            {
                "event": "accept",
                "strategy_id": strategy_id,
                "previous_active": prev,
                "t": time.time(),
            }
        )
        self._write(data)
        return StrategyRecord(**data["strategies"][strategy_id])

    def reject(self, strategy_id: str, *, notes: str = "") -> StrategyRecord:
        data = self._read()
        if strategy_id not in data["strategies"]:
            raise KeyError(strategy_id)
        if data.get("active_id") == strategy_id:
            raise ValueError("Cannot reject the active strategy")
        if data["strategies"][strategy_id]["status"] != "candidate":
            raise ValueError("Only candidates can be rejected")
        data["strategies"][strategy_id]["status"] = "rejected"
        if notes:
            data["strategies"][strategy_id]["notes"] = notes
        data["history"].append(
            {"event": "reject", "strategy_id": strategy_id, "t": time.time()}
        )
        self._write(data)
        return StrategyRecord(**data["strategies"][strategy_id])

    def rollback(self, strategy_id: str | None = None) -> StrategyRecord:
        """Roll active back to strategy_id, or to previous accepted in history."""
        data = self._read()
        target = strategy_id
        if target is None:
            # find previous accept before current active
            accepts = [h for h in data["history"] if h["event"] == "accept"]
            if len(accepts) < 2:
                raise RuntimeError("no prior accepted strategy to roll back to")
            target = accepts[-2]["strategy_id"]
        if target not in data["strategies"]:
            raise KeyError(target)
        rec = data["strategies"][target]
        was_accepted = any(h["event"] == "accept" and h["strategy_id"] == target for h in data["history"])
        if not rec.get("trusted_fixture", False) or not was_accepted or rec["status"] not in {"accepted", "rolled_back"}:
            raise PermissionError("Rollback target is not a previously accepted trusted fixture")
        self.get_source(target)
        current = data.get("active_id")
        if current == target:
            return StrategyRecord(**rec)
        if current and current in data["strategies"]:
            data["strategies"][current]["status"] = "rolled_back"
        data["strategies"][target]["status"] = "accepted"
        data["active_id"] = target
        data["history"].append(
            {
                "event": "rollback",
                "strategy_id": target,
                "from": current,
                "t": time.time(),
            }
        )
        self._write(data)
        return StrategyRecord(**data["strategies"][target])

    def active(self) -> StrategyRecord | None:
        data = self._read()
        aid = data.get("active_id")
        if not aid:
            return None
        rec = data["strategies"][aid]
        if rec["status"] != "accepted" or not rec.get("trusted_fixture", False):
            raise PermissionError("Historical or untrusted active strategy requires independent review")
        self.get_source(aid)
        return StrategyRecord(**rec)

    def get_source(self, strategy_id: str) -> str:
        data = self._read()
        rec = data["strategies"][strategy_id]
        digest = rec["sha256"]
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest) or strategy_id != digest[:16]:
            raise ValueError("Invalid strategy identity")
        path = self.root / "sources" / f"{strategy_id}.py"
        if path.is_symlink():
            raise ValueError("Symbolic-link source artifacts are not permitted")
        source = path.read_text(encoding="utf-8")
        if hashlib.sha256(source.encode("utf-8")).hexdigest() != digest:
            raise ValueError("Stored strategy source hash mismatch")
        return source
