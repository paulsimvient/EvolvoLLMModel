"""Blue / Red scientific environmental prediction competition.

Both teams observe equivalent samples from the authoritative synthetic field
and emit conventional mathematical forecasts. Scores are measured prediction
errors — not combat outcomes. Models do not control geographic entities.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from evostrategy.studio.geo.maritime_lab import MaritimeLab


class Predictor(Protocol):
    model_id: str
    team: str

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> list[dict[str, float]]: ...


@dataclass
class BluePersistencePredictor:
    """Blue: persist last observed speed; zero cross-channel tendency."""

    model_id: str = "blue_persistence_v1"
    team: str = "blue"

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> list[dict[str, float]]:
        out = []
        for s in samples:
            out.append(
                {
                    "x_m": s["x_m"],
                    "y_m": s["y_m"],
                    "u_pred": s["u_obs"],
                    "v_pred": s["v_obs"],
                    "t_s": t_forecast_s,
                }
            )
        return out


@dataclass
class RedHarmonicPredictor:
    """Red: harmonic tidal + residual estimate from observations (least squares)."""

    model_id: str = "red_harmonic_residual_v1"
    team: str = "red"

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> list[dict[str, float]]:
        if not samples:
            return []
        # Fit mean residual û and tidal amp from observed u at known times.
        ts = np.array([s["t_s"] for s in samples], dtype=float)
        us = np.array([s["u_obs"] for s in samples], dtype=float)
        vs = np.array([s["v_obs"] for s in samples], dtype=float)
        period = 12.42 * 3600.0
        omega = 2.0 * math.pi / period
        # u ≈ A + B sin(ωt) + C cos(ωt)
        A = np.column_stack(
            [np.ones_like(ts), np.sin(omega * ts), np.cos(omega * ts)]
        )
        try:
            coef_u, _, _, _ = np.linalg.lstsq(A, us, rcond=None)
            coef_v, _, _, _ = np.linalg.lstsq(A, vs, rcond=None)
        except np.linalg.LinAlgError:
            coef_u = np.array([float(np.mean(us)), 0.0, 0.0])
            coef_v = np.array([float(np.mean(vs)), 0.0, 0.0])

        out = []
        for s in samples:
            # Spatial modulation: apply fitted temporal model at forecast time,
            # scaled by local shear factor from observation y.
            L = 0.45 * 6500.0
            shear = 1.0 / (math.cosh(s["y_m"] / L) ** 2)
            u_t = (
                coef_u[0]
                + coef_u[1] * math.sin(omega * t_forecast_s)
                + coef_u[2] * math.cos(omega * t_forecast_s)
            )
            v_t = (
                coef_v[0]
                + coef_v[1] * math.sin(omega * t_forecast_s)
                + coef_v[2] * math.cos(omega * t_forecast_s)
            )
            out.append(
                {
                    "x_m": s["x_m"],
                    "y_m": s["y_m"],
                    "u_pred": float(u_t * (0.5 + 0.5 * shear)),
                    "v_pred": float(v_t),
                    "t_s": t_forecast_s,
                }
            )
        return out


def sample_observations(
    lab: MaritimeLab, *, n: int = 24, seed: int = 0
) -> list[dict[str, float]]:
    """Draw equivalent observation locations; evaluate authoritative field."""
    rng = np.random.default_rng(seed)
    t = lab.sim_time_s
    samples: list[dict[str, float]] = []
    for _ in range(n):
        x = float(rng.uniform(-8000, 8000))
        y = float(rng.uniform(-5000, 5000))
        u, v = lab.field_velocity(x, y, t)
        samples.append(
            {
                "x_m": x,
                "y_m": y,
                "t_s": t,
                "u_obs": u,
                "v_obs": v,
                "speed_obs": float(math.hypot(u, v)),
            }
        )
    return samples


def score_predictions(
    truth: list[dict[str, float]],
    preds: list[dict[str, float]],
    *,
    wall_time_s: float,
    model_id: str,
    team: str,
) -> dict[str, Any]:
    if len(truth) != len(preds) or not truth:
        return {
            "team": team,
            "model_id": model_id,
            "complete": False,
            "n": 0,
            "mae": None,
            "rmse": None,
            "bias_u": None,
            "bias_v": None,
            "wall_time_s": wall_time_s,
            "note": "prediction/truth length mismatch or empty",
        }
    du = np.array([p["u_pred"] - t["u_true"] for p, t in zip(preds, truth, strict=True)])
    dv = np.array([p["v_pred"] - t["v_true"] for p, t in zip(preds, truth, strict=True)])
    err = np.sqrt(du**2 + dv**2)
    return {
        "team": team,
        "model_id": model_id,
        "complete": True,
        "n": int(len(truth)),
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "bias_u": float(np.mean(du)),
        "bias_v": float(np.mean(dv)),
        "wall_time_s": float(wall_time_s),
        "units": {"error": "m/s", "time": "s"},
    }


def _truth_at(lab: MaritimeLab, samples: list[dict[str, float]], t_f: float) -> list[dict[str, float]]:
    truth = []
    for s in samples:
        u, v = lab.field_velocity(s["x_m"], s["y_m"], t_f)
        truth.append(
            {
                "x_m": s["x_m"],
                "y_m": s["y_m"],
                "t_s": t_f,
                "u_true": u,
                "v_true": v,
                "speed_true": float(math.hypot(u, v)),
            }
        )
    return truth


def run_competition(
    lab: MaritimeLab,
    *,
    n_obs: int = 24,
    forecast_horizon_s: float = 1800.0,
    obs_seed: int = 0,
) -> dict[str, Any]:
    """Compare Blue/Red forecasts against authoritative field at t+horizon."""
    samples = sample_observations(lab, n=n_obs, seed=obs_seed)
    t0 = lab.sim_time_s
    t_f = t0 + forecast_horizon_s
    truth = _truth_at(lab, samples, t_f)

    teams: list[Predictor] = [BluePersistencePredictor(), RedHarmonicPredictor()]
    team_results = []
    residual_features = []
    pred_features: dict[str, list] = {"blue": [], "red": []}
    obs_features = []

    for s in samples:
        lon, lat = lab._xy_to_lonlat(s["x_m"], s["y_m"])
        obs_features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "kind": "measurement",
                    "u_obs": s["u_obs"],
                    "v_obs": s["v_obs"],
                    "t_s": s["t_s"],
                    "units": "m/s",
                },
            }
        )

    for team in teams:
        t_wall0 = time.perf_counter()
        preds = team.predict(samples, t_f)
        wall = time.perf_counter() - t_wall0
        scored = score_predictions(
            truth, preds, wall_time_s=wall, model_id=team.model_id, team=team.team
        )
        team_results.append(scored)
        for p, tr in zip(preds, truth, strict=True):
            lon, lat = lab._xy_to_lonlat(p["x_m"], p["y_m"])
            ru = p["u_pred"] - tr["u_true"]
            rv = p["v_pred"] - tr["v_true"]
            residual = float(math.hypot(ru, rv))
            feat = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "team": team.team,
                    "model_id": team.model_id,
                    "u_pred": p["u_pred"],
                    "v_pred": p["v_pred"],
                    "u_true": tr["u_true"],
                    "v_true": tr["v_true"],
                    "residual_m_s": residual,
                    "t_s": t_f,
                    "units": "m/s",
                },
            }
            pred_features[team.team].append(feat)
            residual_features.append(feat)

    # Temporal comparison: RMSE vs forecast lead time (same obs, same models).
    n_leads = 9
    error_timeline = []
    for i in range(n_leads):
        lead = forecast_horizon_s * i / (n_leads - 1) if n_leads > 1 else forecast_horizon_s
        t_lead = t0 + lead
        truth_i = _truth_at(lab, samples, t_lead)
        row: dict[str, Any] = {
            "t_forecast_s": t_lead,
            "lead_s": lead,
            "blue_rmse": None,
            "red_rmse": None,
            "blue_mae": None,
            "red_mae": None,
        }
        for team in teams:
            preds = team.predict(samples, t_lead)
            scored = score_predictions(
                truth_i, preds, wall_time_s=0.0, model_id=team.model_id, team=team.team
            )
            if scored["complete"]:
                row[f"{team.team}_rmse"] = scored["rmse"]
                row[f"{team.team}_mae"] = scored["mae"]
        error_timeline.append(row)

    complete = [r for r in team_results if r.get("complete")]
    ranking = sorted(complete, key=lambda r: r["rmse"] if r["rmse"] is not None else 1e9)

    return {
        "competition": "scientific_environmental_prediction",
        "coupled_to_entity_control": False,
        "t_obs_s": t0,
        "t_forecast_s": t_f,
        "forecast_horizon_s": forecast_horizon_s,
        "n_obs": n_obs,
        "environmental_data": "SYNTHETIC — predictions scored against synthetic reference",
        "models": {
            "blue": {
                "model_id": "blue_persistence_v1",
                "description": "Persist last observed (u,v); no tidal dynamics",
            },
            "red": {
                "model_id": "red_harmonic_residual_v1",
                "description": "Least-squares harmonic (mean + M2-like sin/cos) with sech² shear scaling",
            },
        },
        "teams": team_results,
        "ranking": [{"team": r["team"], "rmse": r["rmse"], "mae": r["mae"]} for r in ranking],
        "error_timeline": error_timeline,
        "observations": {"type": "FeatureCollection", "features": obs_features},
        "predictions_blue": {
            "type": "FeatureCollection",
            "features": pred_features["blue"],
        },
        "predictions_red": {
            "type": "FeatureCollection",
            "features": pred_features["red"],
        },
        "residuals": {"type": "FeatureCollection", "features": residual_features},
        "reference_truth": truth,
        "field_reference": lab.state().get("field"),
    }
