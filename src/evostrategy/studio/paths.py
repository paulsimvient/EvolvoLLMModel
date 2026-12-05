"""Repository path anchors for Studio."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src"
VENDOR_OE = ROOT / "vendor_eval" / "openevolve"
MATH_EXAMPLE = VENDOR_OE / "examples" / "function_minimization"
MATH_CONFIG = ROOT / "configs" / "studio_math_fm.yaml"
MATH_ARTIFACTS = ROOT / "artifacts" / "studio" / "math_discovery"
SIM_ARTIFACTS = ROOT / "artifacts" / "sim_runs" / "latest"
OPENSPIEL_ARTIFACTS = ROOT / "artifacts" / "studio" / "openspiel"
HISTORICAL_MATH = ROOT / "artifacts" / "phase0" / "openevolve_full_rewrite_run"
APPROVED_FIXTURE = (
    ROOT / "experiments" / "phase0_1_openevolve_mpe2" / "initial_program.py"
)
APPROVED_FIXTURE_SHA256 = (
    "35f06a0177f14f043595415e0275b755e4d07c842ce3ec6594900c04d82108eb"
)
STATIC_DIR = Path(__file__).resolve().parent / "static"
