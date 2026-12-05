"""Bounded independent maritime simulation sessions.

Each session owns configuration, RNG schedule (via MaritimeLab), clock, frames,
and competition measurements. Sessions do not share mutable lab state.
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


@dataclass
class SessionRecord:
    session_id: str
    lab: MaritimeLab
    created_at: float = field(default_factory=time.time)
    last_access: float = field(default_factory=time.time)
    competition: dict[str, Any] = field(default_factory=dict)


class SessionStore:
    def __init__(self, max_sessions: int = MAX_SESSIONS) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, SessionRecord] = {}
        self.max_sessions = max_sessions

    def create(
        self,
        *,
        seed: int = 42,
        population: int = 80,
        max_steps: int = 600,
    ) -> SessionRecord:
        with self._lock:
            self._evict_unlocked()
            if len(self._sessions) >= self.max_sessions:
                # Drop oldest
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
