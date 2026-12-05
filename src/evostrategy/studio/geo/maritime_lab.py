"""Fictional Kuroshima Channel maritime environmental laboratory.

Passive tracer dynamics in a documented synthetic flow field. Cartographic
context is inspired by Japanese inland-sea geography; environmental currents
are SYNTHETIC and are not measured real-world observations.

SI units internally. Geographic render CRS: EPSG:4326.
Compute CRS: EPSG:32653 (UTM 53N) with a local origin at the study center.

Canonical scientific evidence is stored as immutable per-step particle
observations. Presentation GeoJSON (including trajectories) is reconstructed
from those observations. Playback selects a historical view without mutating
the authoritative live simulation.

Not combat/mission simulation. Particles are not vehicles and are not
controlled by evolved programs.
"""
from __future__ import annotations

import math
import threading
import uuid
from dataclasses import dataclass
from typing import Any

import numpy as np
from pyproj import Transformer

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
    "no wind, stratification, or bathymetric steering; "
    "schematic landmask is presentation-only and does not affect the numerical domain."
)
DT_SECONDS = 30.0
TRAIL_DISPLAY_MAX = 240
# Horizontal eddy diffusivity (m^2/s) — documented laboratory parameter.
DIFFUSIVITY_M2_S = 12.0
TIDAL_AMP_M_S = 0.42
TIDAL_PERIOD_S = 12.42 * 3600.0
RESIDUAL_M_S = 0.18
# Bound recorded observation steps retained per experiment (canonical store).
MAX_RECORDED_STEPS = 1200


@dataclass(frozen=True)
class ParticleObservation:
    """Immutable canonical observation for one particle at one simulation step."""

    particle_id: str
    step_index: int
    sim_time_s: float
    x_m: float
    y_m: float
    lon: float
    lat: float
    age_s: float
    # Drift velocity used in the Euler–Maruyama step that produced this state
    # (evaluated at the previous position/time). None for the initial release.
    u_integration_m_s: float | None
    v_integration_m_s: float | None
    # Field evaluated at the recorded position and time (X_k, t_k).
    u_observed_m_s: float
    v_observed_m_s: float
    # Modeled homogeneous-diffusion scales (not trajectory-estimated uncertainty).
    diffusion_scale_1d_m: float
    diffusion_scale_2d_rms_m: float


@dataclass
class Particle:
    particle_id: str
    entity_category: str
    x_m: float
    y_m: float
    age_s: float = 0.0
    u_observed_m_s: float = 0.0
    v_observed_m_s: float = 0.0
    u_integration_m_s: float | None = None
    v_integration_m_s: float | None = None


class MaritimeLab:
    """Authoritative SI-unit passive-tracer maritime laboratory."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._to_lonlat = Transformer.from_crs(CRS_COMPUTE, CRS_RENDER, always_xy=True)
        self._to_proj = Transformer.from_crs(CRS_RENDER, CRS_COMPUTE, always_xy=True)
        self.origin_x, self.origin_y = self._to_proj.transform(
            STUDY_CENTER_LON, STUDY_CENTER_LAT
        )
        self.experiment_id = ""
        self.seed = 42
        self.population = 80
        self.max_steps = 600
        self.diffusivity_m2_s = DIFFUSIVITY_M2_S
        self.step_index = 0
        self.sim_time_s = 0.0
        self.playing = False
        # Retained-window index for historical presentation (0 .. len(observations)-1).
        self.view_index: int | None = None
        self.particles: list[Particle] = []
        # Canonical immutable evidence window. observations[k] corresponds to absolute
        # step retained_first_step + k. Absolute step_index may exceed window length
        # after retention eviction (max_steps may be 5000; MAX_RECORDED_STEPS is 1200).
        self.observations: list[tuple[ParticleObservation, ...]] = []
        self.retained_first_step: int = 0
        self._static_boundary: dict[str, Any] | None = None
        self._static_landmask: list[dict[str, Any]] | None = None
        self.reset(seed=42, population=80, max_steps=600)

    def reset(
        self,
        *,
        seed: int = 42,
        population: int = 80,
        max_steps: int = 600,
        diffusivity_m2_s: float | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            return self._reset_unlocked(
                seed=seed,
                population=population,
                max_steps=max_steps,
                diffusivity_m2_s=diffusivity_m2_s,
            )

    def _reset_unlocked(
        self,
        *,
        seed: int,
        population: int,
        max_steps: int,
        diffusivity_m2_s: float | None,
    ) -> dict[str, Any]:
        self.experiment_id = f"exp-{uuid.uuid4().hex}"
        self.seed = int(seed)
        self.population = int(max(1, min(population, 500)))
        self.max_steps = int(max(10, min(max_steps, 5000)))
        self.diffusivity_m2_s = (
            float(DIFFUSIVITY_M2_S) if diffusivity_m2_s is None else float(max(0.0, diffusivity_m2_s))
        )
        self.step_index = 0
        self.sim_time_s = 0.0
        self.playing = False
        self.view_index = None
        self.observations = []
        self.retained_first_step = 0
        self._static_boundary = None
        self._static_landmask = None
        rng = np.random.default_rng(self.seed)
        self.particles = []
        obs_list: list[ParticleObservation] = []
        for i in range(self.population):
            x = -0.6 * STUDY_HALF_WIDTH_M + float(rng.normal(0, 350))
            y = float(rng.normal(0, 700))
            u_obs, v_obs = self.field_velocity(x, y, self.sim_time_s)
            p = Particle(
                particle_id=f"tr-{i:04d}",
                entity_category="passive_environmental_tracer",
                x_m=x,
                y_m=y,
                age_s=0.0,
                u_observed_m_s=u_obs,
                v_observed_m_s=v_obs,
                u_integration_m_s=None,
                v_integration_m_s=None,
            )
            self.particles.append(p)
            obs_list.append(self._make_observation_unlocked(p, u_int=None, v_int=None))
        self.observations.append(tuple(obs_list))
        return self._presentation_unlocked(live=True)

    def play(self) -> dict[str, Any]:
        with self._lock:
            self.playing = True
            self.view_index = None  # return to live presentation
            return self._meta_unlocked(live=True)

    def pause(self) -> dict[str, Any]:
        with self._lock:
            self.playing = False
            return self._meta_unlocked(live=self.view_index is None)

    def step(self, n: int = 1) -> dict[str, Any]:
        with self._lock:
            self.view_index = None
            for _ in range(max(1, n)):
                if self.step_index >= self.max_steps:
                    self.playing = False
                    break
                self._advance_unlocked()
            return self._presentation_unlocked(live=True)

    def tick_if_playing(self) -> dict[str, Any] | None:
        with self._lock:
            if not self.playing:
                return None
            # Do not advance while a historical view cursor is active.
            if self.view_index is not None:
                return None
            if self.step_index >= self.max_steps:
                self.playing = False
                return self._presentation_unlocked(live=True)
            self._advance_unlocked()
            return self._presentation_unlocked(live=True)

    def seek_frame(self, index: int) -> dict[str, Any]:
        """Select a retained-window frame by list index. Does not mutate live state.

        Does **not** silently substitute another frame when the index is outside
        the retained window — returns ``observation_unavailable``.
        """
        with self._lock:
            if not self.observations:
                return {
                    **self._meta_unlocked(live=True),
                    "error": "observation_unavailable",
                    "requested_frame_index": int(index),
                    "retained_frame_count": 0,
                }
            idx = int(index)
            if idx < 0 or idx >= len(self.observations):
                return {
                    **self._meta_unlocked(live=self.view_index is None),
                    "error": "observation_unavailable",
                    "requested_frame_index": idx,
                    "retained_frame_count": len(self.observations),
                    "retained_first_step": self.retained_first_step,
                    "retained_last_step": self.retained_first_step + len(self.observations) - 1,
                }
            self.view_index = idx
            self.playing = False
            return self._presentation_unlocked(live=False)

    def seek_absolute_step(self, absolute_step: int) -> dict[str, Any]:
        """Select by absolute simulation step_index; unavailable steps are not substituted."""
        with self._lock:
            idx = self._list_index_for_step_unlocked(int(absolute_step))
            if idx is None:
                return {
                    **self._meta_unlocked(live=self.view_index is None),
                    "error": "observation_unavailable",
                    "requested_step_index": int(absolute_step),
                    "retained_first_step": self.retained_first_step,
                    "retained_last_step": (
                        self.retained_first_step + len(self.observations) - 1
                        if self.observations
                        else None
                    ),
                    "retained_frame_count": len(self.observations),
                }
            self.view_index = idx
            self.playing = False
            return self._presentation_unlocked(live=False)

    def clear_view(self) -> dict[str, Any]:
        with self._lock:
            self.view_index = None
            return self._presentation_unlocked(live=True)

    def state(self) -> dict[str, Any]:
        """Read-only presentation of live or historical view. Never advances the clock."""
        with self._lock:
            live = self.view_index is None
            return self._presentation_unlocked(live=live)

    def observation_at(
        self, step_index: int, particle_id: str
    ) -> ParticleObservation | None:
        """Lookup by absolute simulation step_index (not retained-window list index)."""
        with self._lock:
            idx = self._list_index_for_step_unlocked(int(step_index))
            if idx is None:
                return None
            for obs in self.observations[idx]:
                if obs.particle_id == particle_id:
                    return obs
            return None

    def particle(self, particle_id: str) -> dict[str, Any] | None:
        with self._lock:
            if self.view_index is None:
                abs_step = self.step_index
                list_idx = self._list_index_for_step_unlocked(abs_step)
            else:
                list_idx = self.view_index
                abs_step = (
                    self.observations[list_idx][0].step_index
                    if 0 <= list_idx < len(self.observations) and self.observations[list_idx]
                    else -1
                )
            obs = None
            if list_idx is not None and 0 <= list_idx < len(self.observations):
                for o in self.observations[list_idx]:
                    if o.particle_id == particle_id:
                        obs = o
                        break
            if obs is None:
                return None
            trail = self._trail_coords_unlocked(particle_id, abs_step)
            return {
                "kind": "geographic_particle",
                "entity_id": obs.particle_id,
                "entity_category": "passive_environmental_tracer",
                "particle_id": obs.particle_id,
                "observation_id": f"{self.experiment_id}:{obs.step_index}:{obs.particle_id}",
                "experiment_id": self.experiment_id,
                "step_index": obs.step_index,
                "sim_time_s": obs.sim_time_s,
                "lon": obs.lon,
                "lat": obs.lat,
                "x_m": obs.x_m,
                "y_m": obs.y_m,
                "age_s": obs.age_s,
                "u_observed_m_s": obs.u_observed_m_s,
                "v_observed_m_s": obs.v_observed_m_s,
                "field_u_m_s": obs.u_observed_m_s,
                "field_v_m_s": obs.v_observed_m_s,
                "field_speed_m_s": float(math.hypot(obs.u_observed_m_s, obs.v_observed_m_s)),
                "u_integration_m_s": obs.u_integration_m_s,
                "v_integration_m_s": obs.v_integration_m_s,
                "diffusion_scale_1d_m": obs.diffusion_scale_1d_m,
                "diffusion_scale_2d_rms_m": obs.diffusion_scale_2d_rms_m,
                "model_id": MODEL_ID,
                "model_assumptions": MODEL_ASSUMPTIONS,
                "seed": self.seed,
                "history_lonlat": trail,
                "source_code": None,
                "presentation_mode": "live" if self.view_index is None else "playback",
                "units": {
                    "position": "EPSG:4326 lon/lat for render; meters in EPSG:32653 locally",
                    "velocity": "m/s",
                    "time": "s",
                    "diffusivity": "m^2/s",
                    "diffusion_scale": "m (modeled homogeneous diffusion scale, not estimated uncertainty)",
                },
                "temporal_semantics": {
                    "u_observed_m_s": "field velocity at recorded (x,y,t)",
                    "u_integration_m_s": (
                        "drift used in the step that produced this state "
                        "(field at previous position/time); null at release"
                    ),
                },
                "note": (
                    "Passive environmental tracer. No program ancestry. "
                    "Not linked to OpenEvolve candidates. "
                    "Environmental field is SYNTHETIC. "
                    "diffusion_scale_* are modeled unrestricted-diffusion scales, "
                    "not trajectory-derived positional uncertainty."
                ),
            }

    def field_velocity(self, x: float, y: float, t: float) -> tuple[float, float]:
        """Documented synthetic channel velocity field (m/s)."""
        omega = 2.0 * math.pi / TIDAL_PERIOD_S
        L = 0.45 * STUDY_HALF_HEIGHT_M
        shear = 1.0 / math.cosh(y / L) ** 2
        u = RESIDUAL_M_S * shear + TIDAL_AMP_M_S * math.sin(omega * t)
        v = -0.08 * (x / STUDY_HALF_WIDTH_M) * math.cos(omega * t)
        return float(u), float(v)

    def project_roundtrip_error_m(self, lon: float, lat: float) -> float:
        x, y = self._to_proj.transform(lon, lat)
        lon2, lat2 = self._to_lonlat.transform(x, y)
        x2, y2 = self._to_proj.transform(lon2, lat2)
        return float(math.hypot(x2 - x, y2 - y))

    def recorded_observation_copy(self, step_index: int) -> tuple[ParticleObservation, ...] | None:
        """Return immutable observations for an absolute simulation step_index."""
        with self._lock:
            idx = self._list_index_for_step_unlocked(int(step_index))
            if idx is None:
                return None
            return self.observations[idx]

    def memory_stats(self) -> dict[str, Any]:
        with self._lock:
            n_steps = len(self.observations)
            n_part = self.population
            approx_bytes = n_steps * n_part * 14 * 8
            return {
                "experiment_id": self.experiment_id,
                "recorded_steps": n_steps,
                "population": n_part,
                "retained_first_step": self.retained_first_step,
                "retained_last_step": (
                    self.retained_first_step + n_steps - 1 if n_steps else None
                ),
                "live_step_index": self.step_index,
                "approx_observation_payload_bytes": approx_bytes,
                "max_recorded_steps": MAX_RECORDED_STEPS,
                "trail_display_max": TRAIL_DISPLAY_MAX,
                "note": (
                    "approx_observation_payload_bytes is a structural estimate of "
                    "canonical observation numerics — not process RSS. See "
                    "docs/session_memory.md for measured resident memory."
                ),
            }

    def _list_index_for_step_unlocked(self, absolute_step: int) -> int | None:
        if not self.observations:
            return None
        idx = int(absolute_step) - self.retained_first_step
        if idx < 0 or idx >= len(self.observations):
            return None
        return idx

    def _advance_unlocked(self) -> None:
        rng = np.random.default_rng(self.seed + self.step_index + 17)
        dt = DT_SECONDS
        kappa = self.diffusivity_m2_s
        sigma = math.sqrt(2.0 * kappa * dt) if kappa > 0 else 0.0
        t_n = self.sim_time_s
        for p in self.particles:
            u_int, v_int = self.field_velocity(p.x_m, p.y_m, t_n)
            p.x_m += u_int * dt + (float(rng.normal(0, sigma)) if sigma > 0 else 0.0)
            p.y_m += v_int * dt + (float(rng.normal(0, sigma)) if sigma > 0 else 0.0)
            # Absorbing clip at rectangular study bounds (not specular reflection).
            p.x_m = float(np.clip(p.x_m, -STUDY_HALF_WIDTH_M, STUDY_HALF_WIDTH_M))
            p.y_m = float(np.clip(p.y_m, -STUDY_HALF_HEIGHT_M, STUDY_HALF_HEIGHT_M))
            p.age_s += dt
            p.u_integration_m_s = u_int
            p.v_integration_m_s = v_int
        self.sim_time_s = t_n + dt
        self.step_index += 1
        for p in self.particles:
            u_obs, v_obs = self.field_velocity(p.x_m, p.y_m, self.sim_time_s)
            p.u_observed_m_s = u_obs
            p.v_observed_m_s = v_obs
        obs_list = [
            self._make_observation_unlocked(
                p, u_int=p.u_integration_m_s, v_int=p.v_integration_m_s
            )
            for p in self.particles
        ]
        self.observations.append(tuple(obs_list))
        if len(self.observations) > MAX_RECORDED_STEPS:
            drop = len(self.observations) - MAX_RECORDED_STEPS
            self.observations = self.observations[drop:]
            self.retained_first_step += drop
            if self.view_index is not None:
                self.view_index -= drop
                if self.view_index < 0:
                    # Historical cursor referred to an evicted observation — clear it.
                    self.view_index = None

    def _make_observation_unlocked(
        self,
        p: Particle,
        *,
        u_int: float | None,
        v_int: float | None,
    ) -> ParticleObservation:
        lon, lat = self._xy_to_lonlat(p.x_m, p.y_m)
        age = p.age_s
        kappa = self.diffusivity_m2_s
        scale_1d = float(math.sqrt(2.0 * kappa * age)) if age > 0 and kappa > 0 else 0.0
        scale_2d = float(math.sqrt(4.0 * kappa * age)) if age > 0 and kappa > 0 else 0.0
        return ParticleObservation(
            particle_id=p.particle_id,
            step_index=self.step_index,
            sim_time_s=self.sim_time_s,
            x_m=p.x_m,
            y_m=p.y_m,
            lon=lon,
            lat=lat,
            age_s=age,
            u_integration_m_s=u_int,
            v_integration_m_s=v_int,
            u_observed_m_s=p.u_observed_m_s,
            v_observed_m_s=p.v_observed_m_s,
            diffusion_scale_1d_m=scale_1d,
            diffusion_scale_2d_rms_m=scale_2d,
        )

    def _trail_coords_unlocked(
        self, particle_id: str, through_absolute_step: int
    ) -> list[list[float]]:
        """Reconstruct trail from retained observations up to an absolute step."""
        coords: list[list[float]] = []
        end_idx = self._list_index_for_step_unlocked(through_absolute_step)
        if end_idx is None:
            return coords
        start_idx = max(0, end_idx - TRAIL_DISPLAY_MAX + 1)
        for idx in range(start_idx, end_idx + 1):
            for o in self.observations[idx]:
                if o.particle_id == particle_id:
                    coords.append([o.lon, o.lat])
                    break
        return coords

    def _xy_to_lonlat(self, x: float, y: float) -> tuple[float, float]:
        lon, lat = self._to_lonlat.transform(self.origin_x + x, self.origin_y + y)
        return float(lon), float(lat)

    def _lonlat_to_xy(self, lon: float, lat: float) -> tuple[float, float]:
        X, Y = self._to_proj.transform(lon, lat)
        return float(X - self.origin_x), float(Y - self.origin_y)

    def _meta_unlocked(self, *, live: bool) -> dict[str, Any]:
        if live:
            abs_step = self.step_index
            view_time = self.sim_time_s
        elif self.view_index is not None and 0 <= self.view_index < len(self.observations):
            abs_step = self.observations[self.view_index][0].step_index
            view_time = self.observations[self.view_index][0].sim_time_s
        else:
            abs_step = self.step_index
            view_time = self.sim_time_s
        retained_last = (
            self.retained_first_step + len(self.observations) - 1
            if self.observations
            else None
        )
        return {
            "workspace": "EvoStrategy Studio",
            "studio_version": "0.6.2",
            "experiment_id": self.experiment_id,
            "environment_name": "Fictional Kuroshima Channel (synthetic)",
            "model_id": MODEL_ID,
            "model_assumptions": MODEL_ASSUMPTIONS,
            "seed": self.seed,
            "population": self.population,
            "max_steps": self.max_steps,
            "step_index": abs_step,
            "live_step_index": self.step_index,
            "sim_time_s": view_time,
            "live_sim_time_s": self.sim_time_s,
            "playing": self.playing,
            "mode": "live" if live else "playback",
            "frame_count": len(self.observations),
            "view_index": self.view_index,
            "retained_first_step": self.retained_first_step,
            "retained_last_step": retained_last,
            "max_recorded_steps": MAX_RECORDED_STEPS,
            "clock_semantics": {
                "advancement": "client_paced",
                "read_only_get": True,
                "description": (
                    "GET /state never advances the clock. Advancement requires "
                    "POST /step, POST /tick (when playing), or the singleton "
                    "geo runner. Browser polling issues POST /tick while playing; "
                    "this is not an autonomous server wall-clock."
                ),
            },
            "crs_render": CRS_RENDER,
            "crs_compute": f"{CRS_COMPUTE} (local offset from study center)",
            "units": {"velocity": "m/s", "time": "s", "length": "m", "diffusivity": "m^2/s"},
            "parameters": {
                "dt_seconds": DT_SECONDS,
                "diffusivity_m2_s": self.diffusivity_m2_s,
                "tidal_amp_m_s": TIDAL_AMP_M_S,
                "tidal_period_s": TIDAL_PERIOD_S,
                "residual_m_s": RESIDUAL_M_S,
                "boundary": "absorbing_clip_rectangle",
            },
            "environmental_data": "SYNTHETIC — not measured real-world observations",
            "coupled_to_openevolve": False,
            "study_center": {"lon": STUDY_CENTER_LON, "lat": STUDY_CENTER_LAT},
            "dt_seconds": DT_SECONDS,
            "known_limitations": [
                "No bathymetry or wind forcing",
                "Constant eddy diffusivity",
                "Absorbing rectangular clip boundary (not specular reflection)",
                "Schematic landmask is presentation-only",
                "diffusion_scale_* are modeled scales, not estimated uncertainty",
                (
                    f"Only the most recent {MAX_RECORDED_STEPS} absolute steps are retained; "
                    "evicted steps are unavailable (seek does not substitute)."
                ),
            ],
        }

    def _presentation_unlocked(self, *, live: bool) -> dict[str, Any]:
        if live:
            list_idx = self._list_index_for_step_unlocked(self.step_index)
            obs_tuple = self.observations[list_idx] if list_idx is not None else ()
            t_field = self.sim_time_s
            abs_step = self.step_index
        else:
            list_idx = int(self.view_index or 0)
            obs_tuple = (
                self.observations[list_idx]
                if 0 <= list_idx < len(self.observations)
                else ()
            )
            t_field = obs_tuple[0].sim_time_s if obs_tuple else 0.0
            abs_step = obs_tuple[0].step_index if obs_tuple else self.step_index

        particle_features = []
        trail_features = []
        for obs in obs_tuple:
            particle_features.append(
                {
                    "type": "Feature",
                    "id": obs.particle_id,
                    "geometry": {"type": "Point", "coordinates": [obs.lon, obs.lat]},
                    "properties": {
                        "particle_id": obs.particle_id,
                        "entity_category": "passive_environmental_tracer",
                        "observation_id": f"{self.experiment_id}:{obs.step_index}:{obs.particle_id}",
                        "experiment_id": self.experiment_id,
                        "step_index": obs.step_index,
                        "sim_time_s": obs.sim_time_s,
                        "age_s": obs.age_s,
                        "field_u": obs.u_observed_m_s,
                        "field_v": obs.v_observed_m_s,
                        "field_speed": float(
                            math.hypot(obs.u_observed_m_s, obs.v_observed_m_s)
                        ),
                        "u_integration_m_s": obs.u_integration_m_s,
                        "v_integration_m_s": obs.v_integration_m_s,
                        "diffusion_scale_1d_m": obs.diffusion_scale_1d_m,
                        "diffusion_scale_2d_rms_m": obs.diffusion_scale_2d_rms_m,
                        "model_id": MODEL_ID,
                        "seed": self.seed,
                    },
                }
            )
            trail = self._trail_coords_unlocked(obs.particle_id, abs_step)
            if len(trail) >= 2:
                trail_features.append(
                    {
                        "type": "Feature",
                        "id": f"trail-{obs.particle_id}",
                        "geometry": {"type": "LineString", "coordinates": list(trail)},
                        "properties": {
                            "particle_id": obs.particle_id,
                            "through_step": abs_step,
                            "experiment_id": self.experiment_id,
                        },
                    }
                )

        if self._static_boundary is None:
            self._static_boundary = self._boundary_feature_unlocked()
        if self._static_landmask is None:
            self._static_landmask = self._land_features_unlocked()

        return {
            **self._meta_unlocked(live=live),
            "particles": {"type": "FeatureCollection", "features": particle_features},
            "trails": {"type": "FeatureCollection", "features": trail_features},
            "field": {
                "type": "FeatureCollection",
                "features": self._field_grid_unlocked(t_field),
            },
            "boundary": {
                "type": "FeatureCollection",
                "features": [self._static_boundary],
            },
            "landmask": {
                "type": "FeatureCollection",
                "features": self._static_landmask,
            },
            "clock": "geographic_simulation",
            "evidence": "immutable_particle_observations",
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
                "boundary_model": "absorbing_clip",
            },
        }

    def _land_features_unlocked(self) -> list[dict[str, Any]]:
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
                        "note": "Schematic fictional land for laboratory context; not in numerical domain",
                    },
                }
            )
        return feats

    def _field_grid_unlocked(self, t: float) -> list[dict[str, Any]]:
        features: list[dict[str, Any]] = []
        nx, ny = 14, 9
        for ix in range(nx):
            for iy in range(ny):
                x0 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * ix / nx
                y0 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * iy / ny
                x1 = -STUDY_HALF_WIDTH_M + (2 * STUDY_HALF_WIDTH_M) * (ix + 1) / nx
                y1 = -STUDY_HALF_HEIGHT_M + (2 * STUDY_HALF_HEIGHT_M) * (iy + 1) / ny
                xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                u, v = self.field_velocity(xc, yc, t)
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
                            "t_s": t,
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
