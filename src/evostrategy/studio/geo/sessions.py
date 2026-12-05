"""Bounded independent maritime simulation sessions.

Each session owns configuration, RNG schedule (via MaritimeLab), clock, immutable
observations, and competition measurements. Sessions do not share mutable lab state.

GET state is read-only. Advancement requires play/step/tick endpoints.
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from evostrategy.studio.geo.maritime_lab import MaritimeLab

MAX_SESSIONS = 32
MAX_IDLE_S = 3600.0
# Soft memory budget across all session observation payloads (structural estimate).
MAX_TOTAL_OBS_BYTES = 256 * 1024 * 1024


@dataclass
class SessionRecord:
    session_id: str
    lab: MaritimeLab
    created_at: float = field(default_factory=time.time)
    last_access: float = field(default_factory=time.time)
    competition: dict[str, Any] = field(default_factory=dict)


class SessionStore:
    def __init__(
        self,
        max_sessions: int = MAX_SESSIONS,
        max_total_obs_bytes: int = MAX_TOTAL_OBS_BYTES,
    ) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, SessionRecord] = {}
        self.max_sessions = max_sessions
        self.max_total_obs_bytes = max_total_obs_bytes

    def create(
        self,
        *,
        seed: int = 42,
        population: int = 80,
        max_steps: int = 600,
    ) -> SessionRecord:
        with self._lock:
            self._evict_unlocked()
            while len(self._sessions) >= self.max_sessions:
                oldest = min(self._sessions.values(), key=lambda s: s.last_access)
                del self._sessions[oldest.session_id]
            while self._total_obs_bytes_unlocked() > self.max_total_obs_bytes and self._sessions:
                oldest = min(self._sessions.values(), key=lambda s: s.last_access)
                del self._sessions[oldest.session_id]
            sid = uuid.uuid4().hex[:12]
            lab = MaritimeLab()
            lab.reset(seed=seed, population=population, max_steps=max_steps)
            rec = SessionRecord(session_id=sid, lab=lab)
            self._sessions[sid] = rec
            return rec

    def get(self, session_id: str) -> SessionRecord:
        with self._lock:
            rec = self._sessions.get(session_id)
            if rec is None:
                raise KeyError(session_id)
            rec.last_access = time.time()
            return rec

    def list_ids(self) -> list[str]:
        with self._lock:
            return list(self._sessions.keys())

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def stats(self) -> dict[str, Any]:
        with self._lock:
            self._evict_unlocked()
            return {
                "session_count": len(self._sessions),
                "max_sessions": self.max_sessions,
                "max_idle_s": MAX_IDLE_S,
                "approx_total_observation_bytes": self._total_obs_bytes_unlocked(),
                "max_total_obs_bytes": self.max_total_obs_bytes,
                "eviction": "idle_on_access_and_create; oldest_when_over_budget",
            }

    def _total_obs_bytes_unlocked(self) -> int:
        total = 0
        for rec in self._sessions.values():
            total += int(rec.lab.memory_stats()["approx_observation_payload_bytes"])
        return total

    def _evict_unlocked(self) -> None:
        now = time.time()
        dead = [
            sid
            for sid, rec in self._sessions.items()
            if now - rec.last_access > MAX_IDLE_S
        ]
        for sid in dead:
            del self._sessions[sid]


_STORE = SessionStore()


def session_store() -> SessionStore:
    return _STORE
