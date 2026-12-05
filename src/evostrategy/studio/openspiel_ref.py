"""OpenSpiel verification-only mathematical reference analysis."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import OPENSPIEL_ARTIFACTS


def kuhn_cfr_plus(iterations: int = 50) -> dict[str, Any]:
    import pyspiel
    from open_spiel.python.algorithms import cfr, exploitability

    game = pyspiel.load_game("kuhn_poker")
    solver = cfr.CFRPlusSolver(game)
    t0 = time.perf_counter()
    for _ in range(iterations):
        solver.evaluate_and_update_policy()
    expl = float(exploitability.exploitability(game, solver.average_policy()))
    elapsed = time.perf_counter() - t0

    result = {
        "engine": "open-spiel",
        "track": "mathematical_reference_analysis",
        "coupled_to_simulation": False,
        "game": "kuhn_poker",
        "algorithm": "CFRPlusSolver",
        "iterations": iterations,
        "exploitability": expl,
        "wall_time_s": round(elapsed, 4),
        "registered_games": len(pyspiel.registered_names()),
    }

    OPENSPIEL_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    out = OPENSPIEL_ARTIFACTS / "kuhn_cfr_plus_latest.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    result["artifact"] = str(out)
    return result
