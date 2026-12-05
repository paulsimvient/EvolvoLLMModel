"""Benign coastal-estuary particle-dispersion laboratory.

Synthetic environmental dynamics only. Particles are passive tracers — not
vehicles, not mission agents, and not controlled by evolved programs.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from pyproj import Transformer

# Geographic study window: synthetic Chesapeake estuary lab (basemap context only).
# All currents/fields are synthetic — not measured environmental data.
STUDY_CENTER_LON = -76.35
STUDY_CENTER_LAT = 37.25
STUDY_HALF_WIDTH_M = 12_000.0
STUDY_HALF_HEIGHT_M = 8_000.0
MODEL_ID = "synthetic_estuary_tracer_v1"
DT_SECONDS = 30.0  # simulation seconds per step
HISTORY_MAX = 240


@dataclass
class Particle:
    particle_id: str
    x_m: float  # easting in local projected frame
    y_m: float  # northing
    age_s: float = 0.0
    history_lonlat: list[list[float]] = field(default_factory=list)
    field_u: float = 0.0
    field_v: float = 0.0
    field_speed: float = 0.0


class EstuaryLab:
    """Authoritative Python simulation of passive tracers in a synthetic field."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._to_lonlat = Transformer.from_crs(
            "EPSG:32618", "EPSG:4326", always_xy=True
        )
        self._to_proj = Transformer.from_crs(
            "EPSG:4326", "EPSG:32618", always_xy=True
        )
        self.origin_x, self.origin_y = self._to_proj.transform(
            STUDY_CENTER_LON, STUDY_CENTER_LAT
        )
        self.seed = 42
        self.population = 80
        self.max_steps = 600
        self.step_index = 0
        self.sim_time_s = 0.0
        self.playing = False
        self.playback_mode = False  # live computation vs recorded scrub
        self.particles: list[Particle] = []
        self.frames: list[dict[str, Any]] = []
        self.reset(seed=42, population=80, max_steps=600)

    def reset(
        self,
        *,
        seed: int = 42,
        population: int = 80,
        max_steps: int = 600,
    ) -> dict[str, Any]:
        with self._lock:
            self.seed = int(seed)
            self.population = int(max(1, min(population, 500)))
            self.max_steps = int(max(10, min(max_steps, 5000)))
            self.step_index = 0
            self.sim_time_s = 0.0
            self.playing = False
            self.playback_mode = False
            self.frames = []
            rng = np.random.default_rng(self.seed)
            self.particles = []
            for i in range(self.population):
                # Release near a synthetic river mouth west of center.
                x = -0.55 * STUDY_HALF_WIDTH_M + float(rng.normal(0, 400))
                y = float(rng.normal(0, 900))
                p = Particle(particle_id=f"p-{i:04d}", x_m=x, y_m=y)
                lon, lat = self._xy_to_lonlat(x, y)
                p.history_lonlat = [[lon, lat]]
                u, v = self._field(x, y, self.sim_time_s)
                p.field_u, p.field_v = u, v
                p.field_speed = float(math.hypot(u, v))
                self.particles.append(p)
            frame = self._snapshot_unlocked()
            self.frames.append(frame)
            return frame

    def play(self) -> dict[str, Any]:
        with self._lock:
            self.playing = True
            self.playback_mode = False
            return self._meta_unlocked()

    def pause(self) -> dict[str, Any]:
        with self._lock:
            self.playing = False
            return self._meta_unlocked()

    def step(self, n: int = 1) -> dict[str, Any]:
        with self._lock:
            self.playback_mode = False
            for _ in range(max(1, n)):
                if self.step_index >= self.max_steps:
                    self.playing = False
                    break
                self._advance_unlocked()
            return self._snapshot_unlocked()

    def tick_if_playing(self) -> dict[str, Any] | None:
        with self._lock:
            if not self.playing or self.playback_mode:
                return None
            if self.step_index >= self.max_steps:
                self.playing = False
                return self._snapshot_unlocked()
            self._advance_unlocked()
            return self._snapshot_unlocked()

    def seek_frame(self, index: int) -> dict[str, Any]:
        with self._lock:
            if not self.frames:
                return self._snapshot_unlocked()
            idx = int(max(0, min(index, len(self.frames) - 1)))
            self.playback_mode = True
            self.playing = False
            recorded = self.frames[idx]
            # Restore particle view from recorded frame for inspector consistency.
            by_id = {
                f["properties"]["particle_id"]: f for f in recorded["particles"]["features"]
            }
            for p in self.particles:
                feat = by_id.get(p.particle_id)
                if not feat:
                    continue
                coords = feat["geometry"]["coordinates"]
                props = feat["properties"]
                p.x_m, p.y_m = self._lonlat_to_xy(coords[0], coords[1])
                p.age_s = float(props["age_s"])
                p.field_u = float(props["field_u"])
                p.field_v = float(props["field_v"])
                p.field_speed = float(props["field_speed"])
            self.step_index = int(recorded["step_index"])
            self.sim_time_s = float(recorded["sim_time_s"])
            # Return a view marked as recorded playback (independent of live clock).
            frame = {
                **recorded,
                "mode": "playback",
                "playing": False,
                "frame_count": len(self.frames),
            }
            return frame

    def state(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot_unlocked()

    def particle(self, particle_id: str) -> dict[str, Any] | None:
        with self._lock:
            for p in self.particles:
                if p.particle_id == particle_id:
                    lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
                    return {
                        "kind": "geographic_particle",
                        "particle_id": p.particle_id,
                        "lon": lon,
                        "lat": lat,
                        "age_s": p.age_s,
                        "field_u": p.field_u,
                        "field_v": p.field_v,
                        "field_speed": p.field_speed,
                        "model_id": MODEL_ID,
                        "seed": self.seed,
                        "history_lonlat": p.history_lonlat[-HISTORY_MAX:],
                        "source_code": None,
                        "note": (
                            "Passive environmental tracer. No program ancestry. "
                            "Not linked to OpenEvolve candidates."
                        ),
                    }
            return None

    # --- dynamics -----------------------------------------------------------------

    def _field(self, x: float, y: float, t: float) -> tuple[float, float]:
        """Synthetic tidal + river-outflow velocity field (m/s). Documented, fixed."""
        # Semi-diurnal tide period ~12.42 h
        omega = 2.0 * math.pi / (12.42 * 3600.0)
        tidal = 0.35 * math.sin(omega * t)
        # River outflow decays eastward from mouth
        river = 0.45 * math.exp(-((x + 0.5 * STUDY_HALF_WIDTH_M) ** 2) / (2 * 3500**2))
        # Mild shear / gyre term
        gyre_u = -0.05 * (y / STUDY_HALF_HEIGHT_M)
        gyre_v = 0.08 * (x / STUDY_HALF_WIDTH_M) * math.cos(omega * t * 0.5)
        u = tidal + river + gyre_u
        v = 0.12 * math.cos(omega * t) + gyre_v
        return float(u), float(v)

    def _advance_unlocked(self) -> None:
        rng = np.random.default_rng(self.seed + self.step_index + 17)
        dt = DT_SECONDS
        for p in self.particles:
            u, v = self._field(p.x_m, p.y_m, self.sim_time_s)
            # Diffusive noise (m) — environmental mixing, not agent decision
            noise_x = float(rng.normal(0, 8.0))
            noise_y = float(rng.normal(0, 8.0))
            p.x_m += u * dt + noise_x
            p.y_m += v * dt + noise_y
            # Soft reflect at study boundary
            p.x_m = float(np.clip(p.x_m, -STUDY_HALF_WIDTH_M, STUDY_HALF_WIDTH_M))
            p.y_m = float(np.clip(p.y_m, -STUDY_HALF_HEIGHT_M, STUDY_HALF_HEIGHT_M))
            p.age_s += dt
            p.field_u, p.field_v = u, v
            p.field_speed = float(math.hypot(u, v))
            lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
            p.history_lonlat.append([lon, lat])
            if len(p.history_lonlat) > HISTORY_MAX:
                p.history_lonlat = p.history_lonlat[-HISTORY_MAX:]
        self.sim_time_s += dt
        self.step_index += 1
        self.frames.append(self._snapshot_unlocked())
        # Cap recorded frames in memory
        if len(self.frames) > self.max_steps + 1:
            self.frames = self.frames[-(self.max_steps + 1) :]

    def _xy_to_lonlat(self, x: float, y: float) -> tuple[float, float]:
        lon, lat = self._to_lonlat.transform(self.origin_x + x, self.origin_y + y)
        return float(lon), float(lat)

    def _lonlat_to_xy(self, lon: float, lat: float) -> tuple[float, float]:
        X, Y = self._to_proj.transform(lon, lat)
        return float(X - self.origin_x), float(Y - self.origin_y)

    def _meta_unlocked(self) -> dict[str, Any]:
        return {
            "workspace": "EvoStrategy Studio",
            "studio_version": "0.6.0",
            "experiment_id": f"estuary-lab-seed{self.seed}",
            "model_id": MODEL_ID,
            "seed": self.seed,
            "population": self.population,
            "max_steps": self.max_steps,
            "step_index": self.step_index,
            "sim_time_s": self.sim_time_s,
            "playing": self.playing,
            "mode": "playback" if self.playback_mode else "live",
            "frame_count": len(self.frames),
            "crs_render": "EPSG:4326",
            "crs_compute": "EPSG:32618 (local offset from study center)",
            "environmental_data": "SYNTHETIC — not measured real-world observations",
            "coupled_to_openevolve": False,
            "study_center": {"lon": STUDY_CENTER_LON, "lat": STUDY_CENTER_LAT},
            "dt_seconds": DT_SECONDS,
        }

    def _snapshot_unlocked(self) -> dict[str, Any]:
        particle_features = []
        trail_features = []
        for p in self.particles:
            lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
            particle_features.append(
                {
                    "type": "Feature",
                    "id": p.particle_id,
                    "geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "properties": {
                        "particle_id": p.particle_id,
                        "age_s": p.age_s,
                        "field_u": p.field_u,
                        "field_v": p.field_v,
                        "field_speed": p.field_speed,
                        "model_id": MODEL_ID,
                        "seed": self.seed,
                    },
                }
            )
            if len(p.history_lonlat) >= 2:
                trail_features.append(
                    {
                        "type": "Feature",
                        "id": f"trail-{p.particle_id}",
                        "geometry": {
                            "type": "LineString",
                            "coordinates": p.history_lonlat,
                        },
                        "properties": {"particle_id": p.particle_id},
                    }
                )

        # Environmental field grid (synthetic magnitudes for fill visualization)
        field_features = self._field_grid_unlocked()
        boundary = self._boundary_feature_unlocked()

        return {
            **self._meta_unlocked(),
            "particles": {"type": "FeatureCollection", "features": particle_features},
            "trails": {"type": "FeatureCollection", "features": trail_features},
            "field": {"type": "FeatureCollection", "features": field_features},
            "boundary": {"type": "FeatureCollection", "features": [boundary]},
            "clock": "geographic_simulation",
        }

    def _boundary_feature_unlocked(self) -> dict[str, Any]:
        corners = [
            (-STUDY_HALF_WIDTH_M, -STUDY_HALF_HEIGHT_M),
            (STUDY_HALF_WIDTH_M, -STUDY_HALF_HEIGHT_M),
            (STUDY_HALF_WIDTH_M, STUDY_HALF_HEIGHT_M),
            (-STUDY_HALF_WIDTH_M, STUDY_HALF_HEIGHT_M),
            (-STUDY_HALF_WIDTH_M, -STUDY_HALF_HEIGHT_M),
        ]
        coords = [list(self._xy_to_lonlat(x, y)) for x, y in corners]
        return {
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [coords]},
            "properties": {
                "name": "Synthetic estuary study boundary",
                "data_class": "synthetic",
            },
        }

    def _field_grid_unlocked(self) -> list[dict[str, Any]]:
        features: list[dict[str, Any]] = []
        nx, ny = 12, 8
        for ix in range(nx):
            for iy in range(ny):
                x0 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * ix / nx
                y0 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * iy / ny
                x1 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * (ix + 1) / nx
                y1 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * (iy + 1) / ny
                xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                u, v = self._field(xc, yc, self.sim_time_s)
                speed = float(math.hypot(u, v))
                ring = [
                    list(self._xy_to_lonlat(x0, y0)),
                    list(self._xy_to_lonlat(x1, y0)),
                    list(self._xy_to_lonlat(x1, y1)),
                    list(self._xy_to_lonlat(x0, y1)),
                    list(self._xy_to_lonlat(x0, y0)),
                ]
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {"type": "Polygon", "coordinates": [ring]},
                        "properties": {
                            "speed": speed,
                            "u": u,
                            "v": v,
                            "data_class": "synthetic_field",
                        },
                    }
                )
        return features


_lab: EstuaryLab | None = None
_lab_lock = threading.Lock()
_runner_stop = threading.Event()
_runner_thread: threading.Thread | None = None


def get_lab() -> EstuaryLab:
    global _lab
    with _lab_lock:
        if _lab is None:
            _lab = EstuaryLab()
        return _lab


def start_geo_runner(interval_s: float = 0.25) -> None:
    """Background wall-clock driver for live geographic simulation."""
    global _runner_thread
    if _runner_thread is not None and _runner_thread.is_alive():
        return
    _runner_stop.clear()

    def _loop() -> None:
        lab = get_lab()
        while not _runner_stop.is_set():
            lab.tick_if_playing()
            _runner_stop.wait(interval_s)

    _runner_thread = threading.Thread(target=_loop, name="geo-estuary-runner", daemon=True)
    _runner_thread.start()


def stop_geo_runner() -> None:
    _runner_stop.set()
    t = _runner_thread
    if t is not None and t.is_alive():
        t.join(timeout=5.0)
