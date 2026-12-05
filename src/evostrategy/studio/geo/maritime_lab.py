"""Fictional Kuroshima Channel maritime environmental laboratory.

Passive tracer dynamics in a documented synthetic flow field. Cartographic
context is inspired by Japanese inland-sea geography; environmental currents
are SYNTHETIC and are not measured real-world observations.

SI units internally. Geographic render CRS: EPSG:4326.
Compute CRS: EPSG:32653 (UTM 53N) with a local origin at the study center.

Not combat/mission simulation. Particles are not vehicles and are not
controlled by evolved programs.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from pyproj import Transformer

# Fictional channel — cartographic context near the Seto Inland Sea region.
# Environmental dynamics below are synthetic laboratory conditions only.
STUDY_CENTER_LON = 133.20
STUDY_CENTER_LAT = 34.40
STUDY_HALF_WIDTH_M = 10_000.0
STUDY_HALF_HEIGHT_M = 6_500.0
CRS_COMPUTE = "EPSG:32653"
CRS_RENDER = "EPSG:4326"
MODEL_ID = "synthetic_kuroshima_channel_tracer_v1"
MODEL_ASSUMPTIONS = (
    "2D depth-averaged passive advection–diffusion; constant eddy diffusivity; "
    "synthetic tidal constituent + along-channel residual current; "
    "no wind, stratification, or bathymetric steering."
)
DT_SECONDS = 30.0
HISTORY_MAX = 240
# Horizontal eddy diffusivity (m^2/s) — documented laboratory parameter.
DIFFUSIVITY_M2_S = 12.0
# Tidal amplitude (m/s) and period (s) — M2-like synthetic constituent.
TIDAL_AMP_M_S = 0.42
TIDAL_PERIOD_S = 12.42 * 3600.0
# Along-channel residual (m/s).
RESIDUAL_M_S = 0.18


@dataclass
class Particle:
    particle_id: str
    entity_category: str
    x_m: float
    y_m: float
    age_s: float = 0.0
    history_lonlat: list[list[float]] = field(default_factory=list)
    field_u: float = 0.0
    field_v: float = 0.0
    field_speed: float = 0.0
    position_uncertainty_m: float = 0.0


class MaritimeLab:
    """Authoritative SI-unit passive-tracer maritime laboratory."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._to_lonlat = Transformer.from_crs(CRS_COMPUTE, CRS_RENDER, always_xy=True)
        self._to_proj = Transformer.from_crs(CRS_RENDER, CRS_COMPUTE, always_xy=True)
        self.origin_x, self.origin_y = self._to_proj.transform(
            STUDY_CENTER_LON, STUDY_CENTER_LAT
        )
        self.seed = 42
        self.population = 80
        self.max_steps = 600
        self.step_index = 0
        self.sim_time_s = 0.0
        self.playing = False
        self.playback_mode = False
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
                # Release along the western approach to the fictional channel.
                x = -0.6 * STUDY_HALF_WIDTH_M + float(rng.normal(0, 350))
                y = float(rng.normal(0, 700))
                p = Particle(
                    particle_id=f"tr-{i:04d}",
                    entity_category="passive_environmental_tracer",
                    x_m=x,
                    y_m=y,
                    position_uncertainty_m=float(math.sqrt(2.0 * DIFFUSIVITY_M2_S * DT_SECONDS)),
                )
                lon, lat = self._xy_to_lonlat(x, y)
                p.history_lonlat = [[lon, lat]]
                u, v = self.field_velocity(x, y, self.sim_time_s)
                p.field_u, p.field_v, p.field_speed = u, v, float(math.hypot(u, v))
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
            by_id = {
                f["properties"]["particle_id"]: f for f in recorded["particles"]["features"]
            }
            for p in self.particles:
                feat = by_id.get(p.particle_id)
                if not feat:
                    continue
                coords = feat["geometry"]["coordinates"]
                props = feat["properties"]
                p.x_m, p.y_m = self._lonlat_to_xy(float(coords[0]), float(coords[1]))
                p.age_s = float(props["age_s"])
                p.field_u = float(props["field_u"])
                p.field_v = float(props["field_v"])
                p.field_speed = float(props["field_speed"])
            self.step_index = int(recorded["step_index"])
            self.sim_time_s = float(recorded["sim_time_s"])
            return {
                **recorded,
                "mode": "playback",
                "playing": False,
                "frame_count": len(self.frames),
            }

    def state(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot_unlocked()

    def particle(self, particle_id: str) -> dict[str, Any] | None:
        with self._lock:
            for p in self.particles:
                if p.particle_id != particle_id:
                    continue
                lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
                return {
                    "kind": "geographic_particle",
                    "entity_id": p.particle_id,
                    "entity_category": p.entity_category,
                    "particle_id": p.particle_id,
                    "lon": lon,
                    "lat": lat,
                    "x_m": p.x_m,
                    "y_m": p.y_m,
                    "age_s": p.age_s,
                    "field_u_m_s": p.field_u,
                    "field_v_m_s": p.field_v,
                    "field_speed_m_s": p.field_speed,
                    "position_uncertainty_m": p.position_uncertainty_m,
                    "model_id": MODEL_ID,
                    "model_assumptions": MODEL_ASSUMPTIONS,
                    "seed": self.seed,
                    "history_lonlat": p.history_lonlat[-HISTORY_MAX:],
                    "source_code": None,
                    "units": {
                        "position": "EPSG:4326 lon/lat for render; meters in EPSG:32653 locally",
                        "velocity": "m/s",
                        "time": "s",
                        "diffusivity": "m^2/s",
                    },
                    "note": (
                        "Passive environmental tracer. No program ancestry. "
                        "Not linked to OpenEvolve candidates. "
                        "Environmental field is SYNTHETIC."
                    ),
                }
            return None

    @staticmethod
    def field_velocity(x: float, y: float, t: float) -> tuple[float, float]:
        """Documented synthetic channel velocity field (m/s).

        u(x,y,t) = U_residual * sech^2(y/L) + U_tide * sin(ωt)
        v(x,y,t) = -0.08 * (x/W) * cos(ωt)   # weak cross-channel exchange
        """
        omega = 2.0 * math.pi / TIDAL_PERIOD_S
        L = 0.45 * STUDY_HALF_HEIGHT_M
        shear = 1.0 / math.cosh(y / L) ** 2
        u = RESIDUAL_M_S * shear + TIDAL_AMP_M_S * math.sin(omega * t)
        v = -0.08 * (x / STUDY_HALF_WIDTH_M) * math.cos(omega * t)
        return float(u), float(v)

    def project_roundtrip_error_m(self, lon: float, lat: float) -> float:
        """Meters of closure error for lon/lat → projected → lon/lat."""
        x, y = self._to_proj.transform(lon, lat)
        lon2, lat2 = self._to_lonlat.transform(x, y)
        # Approximate meters using local projection delta.
        x2, y2 = self._to_proj.transform(lon2, lat2)
        return float(math.hypot(x2 - x, y2 - y))

    def _advance_unlocked(self) -> None:
        # Drop divergent future frames if resuming after seek/playback.
        self.frames = self.frames[: self.step_index + 1]
        rng = np.random.default_rng(self.seed + self.step_index + 17)
        dt = DT_SECONDS
        sigma = math.sqrt(2.0 * DIFFUSIVITY_M2_S * dt)
        for p in self.particles:
            u, v = self.field_velocity(p.x_m, p.y_m, self.sim_time_s)
            p.x_m += u * dt + float(rng.normal(0, sigma))
            p.y_m += v * dt + float(rng.normal(0, sigma))
            p.x_m = float(np.clip(p.x_m, -STUDY_HALF_WIDTH_M, STUDY_HALF_WIDTH_M))
            p.y_m = float(np.clip(p.y_m, -STUDY_HALF_HEIGHT_M, STUDY_HALF_HEIGHT_M))
            p.age_s += dt
            p.field_u, p.field_v = u, v
            p.field_speed = float(math.hypot(u, v))
            p.position_uncertainty_m = float(math.sqrt(2.0 * DIFFUSIVITY_M2_S * p.age_s))
            lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
            p.history_lonlat.append([lon, lat])
            if len(p.history_lonlat) > HISTORY_MAX:
                p.history_lonlat = p.history_lonlat[-HISTORY_MAX:]
        self.sim_time_s += dt
        self.step_index += 1
        self.frames.append(self._snapshot_unlocked())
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
            "experiment_id": f"kuroshima-channel-seed{self.seed}",
            "environment_name": "Fictional Kuroshima Channel (synthetic)",
            "model_id": MODEL_ID,
            "model_assumptions": MODEL_ASSUMPTIONS,
            "seed": self.seed,
            "population": self.population,
            "max_steps": self.max_steps,
            "step_index": self.step_index,
            "sim_time_s": self.sim_time_s,
            "playing": self.playing,
            "mode": "playback" if self.playback_mode else "live",
            "frame_count": len(self.frames),
            "crs_render": CRS_RENDER,
            "crs_compute": f"{CRS_COMPUTE} (local offset from study center)",
            "units": {"velocity": "m/s", "time": "s", "length": "m", "diffusivity": "m^2/s"},
            "parameters": {
                "dt_seconds": DT_SECONDS,
                "diffusivity_m2_s": DIFFUSIVITY_M2_S,
                "tidal_amp_m_s": TIDAL_AMP_M_S,
                "tidal_period_s": TIDAL_PERIOD_S,
                "residual_m_s": RESIDUAL_M_S,
            },
            "environmental_data": "SYNTHETIC — not measured real-world observations",
            "coupled_to_openevolve": False,
            "study_center": {"lon": STUDY_CENTER_LON, "lat": STUDY_CENTER_LAT},
            "dt_seconds": DT_SECONDS,
            "known_limitations": [
                "No bathymetry or wind forcing",
                "Constant eddy diffusivity",
                "Reflecting rectangular study boundary",
                "Cartographic basemap is context only",
            ],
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
                        "entity_category": p.entity_category,
                        "age_s": p.age_s,
                        "field_u": p.field_u,
                        "field_v": p.field_v,
                        "field_speed": p.field_speed,
                        "position_uncertainty_m": p.position_uncertainty_m,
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
        return {
            **self._meta_unlocked(),
            "particles": {"type": "FeatureCollection", "features": particle_features},
            "trails": {"type": "FeatureCollection", "features": trail_features},
            "field": {"type": "FeatureCollection", "features": self._field_grid_unlocked()},
            "boundary": {
                "type": "FeatureCollection",
                "features": [self._boundary_feature_unlocked()],
            },
            "landmask": {
                "type": "FeatureCollection",
                "features": self._land_features_unlocked(),
            },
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
                "name": "Synthetic Kuroshima Channel study boundary",
                "data_class": "synthetic",
            },
        }

    def _land_features_unlocked(self) -> list[dict[str, Any]]:
        """Schematic fictional islands for dark maritime presentation (not OSM land)."""
        islands = [
            ("kuroshima-north", -2000, 2800, 3500, 1800),
            ("kuroshima-south", 1500, -3200, 4200, 1600),
        ]
        feats = []
        for name, cx, cy, w, h in islands:
            ring = [
                list(self._xy_to_lonlat(cx - w / 2, cy - h / 2)),
                list(self._xy_to_lonlat(cx + w / 2, cy - h / 2)),
                list(self._xy_to_lonlat(cx + w / 2, cy + h / 2)),
                list(self._xy_to_lonlat(cx - w / 2, cy + h / 2)),
                list(self._xy_to_lonlat(cx - w / 2, cy - h / 2)),
            ]
            feats.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                    "properties": {
                        "name": name,
                        "data_class": "fictional_schematic_land",
                        "note": "Schematic fictional land for laboratory context",
                    },
                }
            )
        return feats

    def _field_grid_unlocked(self) -> list[dict[str, Any]]:
        features: list[dict[str, Any]] = []
        nx, ny = 14, 9
        for ix in range(nx):
            for iy in range(ny):
                x0 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * ix / nx
                y0 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * iy / ny
                x1 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * (ix + 1) / nx
                y1 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * (iy + 1) / ny
                xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                u, v = self.field_velocity(xc, yc, self.sim_time_s)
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
                            "units": "m/s",
                        },
                    }
                )
        return features


_lab: MaritimeLab | None = None
_lab_lock = threading.Lock()
_runner_stop = threading.Event()
_runner_thread: threading.Thread | None = None


def get_lab() -> MaritimeLab:
    global _lab
    with _lab_lock:
        if _lab is None:
            _lab = MaritimeLab()
        return _lab


def start_geo_runner(interval_s: float = 0.25) -> None:
    global _runner_thread
    if _runner_thread is not None and _runner_thread.is_alive():
        return
    _runner_stop.clear()

    def _loop() -> None:
        lab = get_lab()
        while not _runner_stop.is_set():
            lab.tick_if_playing()
            _runner_stop.wait(interval_s)

    _runner_thread = threading.Thread(
        target=_loop, name="geo-maritime-runner", daemon=True
    )
    _runner_thread.start()


def stop_geo_runner() -> None:
    _runner_stop.set()
    t = _runner_thread
    if t is not None and t.is_alive():
        t.join(timeout=5.0)
