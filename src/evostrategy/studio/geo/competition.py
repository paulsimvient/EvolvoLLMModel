"""Blue / Red scientific environmental prediction competition.

Both teams observe equivalent samples from an atomic authoritative snapshot
and emit conventional mathematical forecasts. Scores are measured prediction
errors — not combat outcomes. Models do not control geographic entities.

Underdetermined fits are detected and reported; they are not presented as
scientifically validated model comparisons.
"""
from __future__ import annotations

import math
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from evostrategy.studio.geo.maritime_lab import MaritimeLab


class Predictor(Protocol):
    model_id: str
    team: str

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> tuple[list[dict[str, float]], dict[str, Any]]: ...


@dataclass
class BluePersistencePredictor:
    """Blue: persist last observed velocity; zero dynamics."""

    model_id: str = "blue_persistence_v1"
    team: str = "blue"

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> tuple[list[dict[str, float]], dict[str, Any]]:
        out = []
        for s in samples:
            out.append(
                {
                    "sample_id": s["sample_id"],
                    "x_m": s["x_m"],
                    "y_m": s["y_m"],
                    "u_pred": s["u_obs"],
                    "v_pred": s["v_obs"],
                    "t_s": t_forecast_s,
                }
            )
        meta = {
            "identifiable": True,
            "design_rank": None,
            "design_ncols": None,
            "fit_status": "persistence_no_fit",
        }
        return out, meta


@dataclass
class RedHarmonicPredictor:
    """Red: harmonic tidal + residual estimate (least squares)."""

    model_id: str = "red_harmonic_residual_v1"
    team: str = "red"

    def predict(
        self, samples: list[dict[str, float]], t_forecast_s: float
    ) -> tuple[list[dict[str, float]], dict[str, Any]]:
        if not samples:
            return [], {
                "identifiable": False,
                "design_rank": 0,
                "design_ncols": 3,
                "fit_status": "empty",
            }
        ts = np.array([s["t_s"] for s in samples], dtype=float)
        us = np.array([s["u_obs"] for s in samples], dtype=float)
        vs = np.array([s["v_obs"] for s in samples], dtype=float)
        period = 12.42 * 3600.0
        omega = 2.0 * math.pi / period
        A = np.column_stack(
            [np.ones_like(ts), np.sin(omega * ts), np.cos(omega * ts)]
        )
        rank = int(np.linalg.matrix_rank(A, tol=1e-9))
        ncols = int(A.shape[1])
        identifiable = rank >= ncols
        try:
            coef_u, _, _, _ = np.linalg.lstsq(A, us, rcond=None)
            coef_v, _, _, _ = np.linalg.lstsq(A, vs, rcond=None)
        except np.linalg.LinAlgError:
            coef_u = np.array([float(np.mean(us)), 0.0, 0.0])
            coef_v = np.array([float(np.mean(vs)), 0.0, 0.0])
            identifiable = False

        out = []
        for s in samples:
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
                    "sample_id": s["sample_id"],
                    "x_m": s["x_m"],
                    "y_m": s["y_m"],
                    "u_pred": float(u_t * (0.5 + 0.5 * shear)),
                    "v_pred": float(v_t),
                    "t_s": t_forecast_s,
                }
            )
        meta = {
            "identifiable": identifiable,
            "design_rank": rank,
            "design_ncols": ncols,
            "fit_status": "identifiable" if identifiable else "underdetermined",
            "note": (
                None
                if identifiable
                else (
                    "All observation times identical or otherwise rank-deficient; "
                    "harmonic coefficients are not independently identifiable. "
                    "Scores must not be interpreted as a validated model comparison."
                )
            ),
        }
        return out, meta


def score_predictions(
    truth: list[dict[str, float]],
    preds: list[dict[str, float]],
    *,
    wall_time_s: float,
    model_id: str,
    team: str,
    fit_meta: dict[str, Any],
) -> dict[str, Any]:
    by_id_truth = {t["sample_id"]: t for t in truth}
    by_id_pred = {p["sample_id"]: p for p in preds}
    ids = sorted(set(by_id_truth) & set(by_id_pred))
    if not ids or len(ids) != len(truth) or len(ids) != len(preds):
        return {
            "team": team,
            "model_id": model_id,
            "complete": False,
            "scientifically_interpretable": False,
            "n": 0,
            "mae": None,
            "rmse": None,
            "bias_u": None,
            "bias_v": None,
            "wall_time_s": wall_time_s,
            "fit": fit_meta,
            "note": "prediction/truth identity mismatch or empty",
        }

    paired_truth = [by_id_truth[i] for i in ids]
    paired_pred = [by_id_pred[i] for i in ids]
    for t, p in zip(paired_truth, paired_pred, strict=True):
        for key in ("u_true", "v_true"):
            if not math.isfinite(float(t[key])):
                return {
                    "team": team,
                    "model_id": model_id,
                    "complete": False,
                    "scientifically_interpretable": False,
                    "n": 0,
                    "mae": None,
                    "rmse": None,
                    "bias_u": None,
                    "bias_v": None,
                    "wall_time_s": wall_time_s,
                    "fit": fit_meta,
                    "note": "nonfinite truth value",
                }
        for key in ("u_pred", "v_pred"):
            if not math.isfinite(float(p[key])):
                return {
                    "team": team,
                    "model_id": model_id,
                    "complete": False,
                    "scientifically_interpretable": False,
                    "n": 0,
                    "mae": None,
                    "rmse": None,
                    "bias_u": None,
                    "bias_v": None,
                    "wall_time_s": wall_time_s,
                    "fit": fit_meta,
                    "note": "nonfinite prediction value",
                }

    du = np.array(
        [p["u_pred"] - t["u_true"] for p, t in zip(paired_pred, paired_truth, strict=True)]
    )
    dv = np.array(
        [p["v_pred"] - t["v_true"] for p, t in zip(paired_pred, paired_truth, strict=True)]
    )
    err = np.sqrt(du**2 + dv**2)
    identifiable = bool(fit_meta.get("identifiable", True))
    return {
        "team": team,
        "model_id": model_id,
        "complete": True,
        "scientifically_interpretable": identifiable,
        "n": int(len(ids)),
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "bias_u": float(np.mean(du)),
        "bias_v": float(np.mean(dv)),
        "wall_time_s": float(wall_time_s),
        "units": {"error": "m/s", "time": "s"},
        "fit": fit_meta,
        "note": fit_meta.get("note"),
    }


def run_competition(
    lab: MaritimeLab,
    *,
    n_obs: int = 24,
    forecast_horizon_s: float = 1800.0,
    obs_seed: int = 0,
) -> dict[str, Any]:
    """Atomically snapshot the lab, then score Blue/Red forecasts against that snapshot."""
    competition_id = f"cmp-{uuid.uuid4().hex[:12]}"

    # --- Atomic observation / truth construction under the lab lock -------------
    with lab._lock:
        experiment_id = lab.experiment_id
        observation_frame_index = lab.step_index
        t0 = lab.sim_time_s
        t_f = t0 + forecast_horizon_s
        rng = np.random.default_rng(obs_seed)
        samples: list[dict[str, float | str]] = []
        truth: list[dict[str, float | str]] = []
        for i in range(n_obs):
            sid = f"{competition_id}:s{i:04d}"
            x = float(rng.uniform(-8000, 8000))
            y = float(rng.uniform(-5000, 5000))
            u0, v0 = lab.field_velocity(x, y, t0)
            uf, vf = lab.field_velocity(x, y, t_f)
            samples.append(
                {
                    "sample_id": sid,
                    "x_m": x,
                    "y_m": y,
                    "t_s": t0,
                    "u_obs": u0,
                    "v_obs": v0,
                    "speed_obs": float(math.hypot(u0, v0)),
                }
            )
            truth.append(
                {
                    "sample_id": sid,
                    "x_m": x,
                    "y_m": y,
                    "t_s": t_f,
                    "u_true": uf,
                    "v_true": vf,
                    "speed_true": float(math.hypot(uf, vf)),
                }
            )
        field_ref = {
            "type": "FeatureCollection",
            "features": lab._field_grid_unlocked(t0),
        }
        # Materialize lon/lat for features while still under lock.
        obs_features = []
        for s in samples:
            lon, lat = lab._xy_to_lonlat(float(s["x_m"]), float(s["y_m"]))
            obs_features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "properties": {
                        "kind": "measurement",
                        "sample_id": s["sample_id"],
                        "u_obs": s["u_obs"],
                        "v_obs": s["v_obs"],
                        "t_s": s["t_s"],
                        "observation_frame_index": observation_frame_index,
                        "experiment_id": experiment_id,
                        "units": "m/s",
                    },
                }
            )

    # Predictors run outside the lock (pure functions of the frozen sample list).
    teams: list[Predictor] = [BluePersistencePredictor(), RedHarmonicPredictor()]
    team_results = []
    residual_features = []
    pred_features: dict[str, list] = {"blue": [], "red": []}

    for team in teams:
        t_wall0 = time.perf_counter()
        preds, fit_meta = team.predict(samples, t_f)  # type: ignore[arg-type]
        wall = time.perf_counter() - t_wall0
        scored = score_predictions(
            truth,  # type: ignore[arg-type]
            preds,
            wall_time_s=wall,
            model_id=team.model_id,
            team=team.team,
            fit_meta=fit_meta,
        )
        team_results.append(scored)
        truth_by = {t["sample_id"]: t for t in truth}
        for p in preds:
            tr = truth_by[p["sample_id"]]
            lon, lat = lab._xy_to_lonlat(float(p["x_m"]), float(p["y_m"]))
            ru = float(p["u_pred"]) - float(tr["u_true"])
            rv = float(p["v_pred"]) - float(tr["v_true"])
            residual = float(math.hypot(ru, rv))
            feat = {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "team": team.team,
                    "model_id": team.model_id,
                    "sample_id": p["sample_id"],
                    "u_pred": p["u_pred"],
                    "v_pred": p["v_pred"],
                    "u_true": tr["u_true"],
                    "v_true": tr["v_true"],
                    "residual_m_s": residual,
                    "t_s": t_f,
                    "observation_frame_index": observation_frame_index,
                    "experiment_id": experiment_id,
                    "identifiable": fit_meta.get("identifiable"),
                    "units": "m/s",
                },
            }
            pred_features[team.team].append(feat)
            residual_features.append(feat)

    n_leads = 9
    error_timeline = []
    for i in range(n_leads):
        lead = forecast_horizon_s * i / (n_leads - 1) if n_leads > 1 else forecast_horizon_s
        t_lead = t0 + lead
        # Truth at lead uses the same frozen sample locations (field is deterministic).
        truth_i = []
        for s in samples:
            u, v = lab.field_velocity(float(s["x_m"]), float(s["y_m"]), t_lead)
            truth_i.append(
                {
                    "sample_id": s["sample_id"],
                    "x_m": s["x_m"],
                    "y_m": s["y_m"],
                    "t_s": t_lead,
                    "u_true": u,
                    "v_true": v,
                }
            )
        row: dict[str, Any] = {
            "t_forecast_s": t_lead,
            "lead_s": lead,
            "blue_rmse": None,
            "red_rmse": None,
            "blue_mae": None,
            "red_mae": None,
            "blue_interpretable": None,
            "red_interpretable": None,
        }
        for team in teams:
            preds, fit_meta = team.predict(samples, t_lead)  # type: ignore[arg-type]
            scored = score_predictions(
                truth_i,  # type: ignore[arg-type]
                preds,
                wall_time_s=0.0,
                model_id=team.model_id,
                team=team.team,
                fit_meta=fit_meta,
            )
            row[f"{team.team}_rmse"] = scored["rmse"]
            row[f"{team.team}_mae"] = scored["mae"]
            row[f"{team.team}_interpretable"] = scored["scientifically_interpretable"]
        error_timeline.append(row)

    interpretable = [
        r for r in team_results if r.get("complete") and r.get("scientifically_interpretable")
    ]
    ranking = sorted(
        interpretable, key=lambda r: r["rmse"] if r["rmse"] is not None else 1e9
    )
    any_underdetermined = any(
        not r.get("scientifically_interpretable") for r in team_results if r.get("complete")
    )
    if len(interpretable) == 0:
        comparison_status = "incomplete"
        comparison_note = "No scientifically interpretable predictors; comparison incomplete."
    elif len(interpretable) == 1:
        comparison_status = "incomplete"
        comparison_note = (
            "Only one scientifically interpretable predictor remains; "
            "this is an incomplete model comparison, not a validated ranking between teams."
        )
    else:
        comparison_status = "complete"
        comparison_note = "Multiple scientifically interpretable predictors ranked by RMSE."

    return {
        "competition_id": competition_id,
        "competition": "scientific_environmental_prediction",
        "comparison_status": comparison_status,
        "comparison_note": comparison_note,
        "coupled_to_entity_control": False,
        "experiment_id": experiment_id,
        "observation_frame_index": observation_frame_index,
        "observation_id": f"{experiment_id}:frame:{observation_frame_index}",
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
        "ranking": [
            {
                "team": r["team"],
                "rmse": r["rmse"],
                "mae": r["mae"],
                "scientifically_interpretable": r["scientifically_interpretable"],
            }
            for r in ranking
        ],
        "ranking_note": (
            "Ranking includes only scientifically_interpretable complete scores. "
            "Underdetermined fits are retained in teams[] but excluded from ranking."
            if any_underdetermined
            else "All complete scores are scientifically interpretable under reported fit status."
        ),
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
        "field_reference": field_ref,
    }


# Back-compat helper used by older tests
def sample_observations(
    lab: MaritimeLab, *, n: int = 24, seed: int = 0
) -> list[dict[str, float]]:
    result = run_competition(lab, n_obs=n, forecast_horizon_s=60.0, obs_seed=seed)
    out = []
    for feat in result["observations"]["features"]:
        props = feat["properties"]
        coords = feat["geometry"]["coordinates"]
        # Recover x,y via lab projection
        x, y = lab._lonlat_to_xy(coords[0], coords[1])
        out.append(
            {
                "sample_id": props["sample_id"],
                "x_m": x,
                "y_m": y,
                "t_s": props["t_s"],
                "u_obs": props["u_obs"],
                "v_obs": props["v_obs"],
            }
        )
    return out
