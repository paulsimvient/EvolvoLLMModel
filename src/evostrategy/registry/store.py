"""Filesystem strategy registry: register, accept, reject, rollback."""

from __future__ import annotations

import hashlib
import json
import shutil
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
        self.index_path.write_text(json.dumps(data, indent=2, sort_keys=True))

    def register_candidate(
        self,
        source: str,
        *,
        parent_id: str | None = None,
        metrics: dict[str, Any] | None = None,
        notes: str = "",
    ) -> StrategyRecord:
        sha = hashlib.sha256(source.encode()).hexdigest()
        sid = sha[:16]
        src_path = self.root / "sources" / f"{sid}.py"
        src_path.write_text(source)
        rec = StrategyRecord(
            strategy_id=sid,
            sha256=sha,
            status="candidate",
            source_path=str(src_path),
            parent_id=parent_id,
            created_at=time.time(),
            metrics=dict(metrics or {}),
            notes=notes,
        )
        data = self._read()
        data["strategies"][sid] = asdict(rec)
        data["history"].append({"event": "register", "strategy_id": sid, "t": rec.created_at})
        self._write(data)
        return rec

    def accept(self, strategy_id: str, *, notes: str = "") -> StrategyRecord:
        data = self._read()
        if strategy_id not in data["strategies"]:
            raise KeyError(strategy_id)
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
        current = data.get("active_id")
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
        return StrategyRecord(**data["strategies"][aid])

    def get_source(self, strategy_id: str) -> str:
        data = self._read()
        path = Path(data["strategies"][strategy_id]["source_path"])
        return path.read_text()
