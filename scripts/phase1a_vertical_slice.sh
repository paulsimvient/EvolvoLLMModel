#!/usr/bin/env bash
# Phase 1A vertical slice: runtime + trust-separated eval + registry + viz + evidence
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ART="$ROOT/artifacts/phase1a"
PY="${OE_VENV:-$ROOT/vendor_eval/openevolve/.venv/bin/python}"
# Prefer swarm env if it has mpe2
if /tmp/swarm_env_eval/bin/python3 -c "import mpe2" 2>/dev/null; then
  PY=/tmp/swarm_env_eval/bin/python3
fi
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
export PATH="/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
mkdir -p "$ART"

echo "==== PHASE1A $(date) ====" | tee "$ART/run.txt"
docker info >/dev/null
bash "$ROOT/scripts/phase1a_build_untrusted_image.sh" | tee -a "$ART/run.txt"

"$PY" - <<'PY' | tee -a "$ART/run.txt"
import json, hashlib, shutil
from pathlib import Path
import sys
ROOT = Path("/Users/paulcummings/iCloud Drive (Archive)/Documents/code/EvoStrategy")
sys.path.insert(0, str(ROOT / "src"))
ART = ROOT / "artifacts/phase1a"
ART.mkdir(exist_ok=True)

from evostrategy.registry.store import StrategyRegistry
from evostrategy.runtime.agents import load_select_action_from_source, run_shared_policy_episode
from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file
from evostrategy.viz.trajectory_html import render_episode_html
from evostrategy.security.isolation import require_isolation_for_untrusted, IsolationUnavailableError
import evostrategy.security.isolation as iso
from evostrategy.security.isolation import IsolationStatus

# --- Incumbent policy (handcrafted, accepted after trusted eval) ---
INCUMBENT = (ROOT / "experiments/phase0_1_openevolve_mpe2/initial_program.py").read_text()
# Use a pure select_action body for registry (file has comments/markers — OK)

reg = StrategyRegistry(ART / "registry")
inc = reg.register_candidate(INCUMBENT, notes="handcrafted incumbent")

# Trusted isolated evaluation of incumbent (candidate never in trusted process)
evdir = ART / "evidence"
inc_eval = evaluate_candidate_file(
    ROOT / "experiments/phase0_1_openevolve_mpe2/initial_program.py",
    seeds=[0, 1],
    max_steps=15,
    evidence_dir=evdir,
)
(ART / "incumbent_trusted_eval.json").write_text(json.dumps(inc_eval, indent=2))
assert inc_eval["ok"] and inc_eval["trust_boundary"]["candidate_exec_in_trusted_process"] is False
reg.accept(inc.strategy_id, notes="accepted after trust-separated eval")

# --- LLM-generated candidate from Phase 0.1 artifacts (benign reuse) ---
cand_paths = sorted((ROOT / "artifacts/phase0_1/candidates").glob("*.py"))
# Prefer a generated child, not the incumbent dump if present
gen = None
for p in cand_paths:
    if "56d650dc" in p.name:
        continue
    gen = p
    break
if gen is None:
    gen = cand_paths[0]
gen_src = gen.read_text()
crec = reg.register_candidate(gen_src, parent_id=inc.strategy_id, notes=f"from {gen.name}")
gen_eval = evaluate_candidate_file(gen, seeds=[0, 1], max_steps=15, evidence_dir=evdir)
(ART / "generated_trusted_eval.json").write_text(json.dumps(gen_eval, indent=2))
assert gen_eval["ok"]

# Accept/reject based on trusted metrics only (no fabricated improvement)
inc_score = float(inc_eval["metrics"]["combined_score"])
gen_score = float(gen_eval["metrics"]["combined_score"])
if gen_score > inc_score:
    reg.accept(crec.strategy_id, notes=f"improved {inc_score} -> {gen_score}")
    decision = "accept"
else:
    reg.reject(crec.strategy_id, notes=f"no improvement {gen_score} vs {inc_score}")
    decision = "reject"

# Rollback demo: accept a third noop then roll back
noop = INCUMBENT + "\n# noop marker\n"
nrec = reg.register_candidate(noop, parent_id=reg.active().strategy_id)
# Evaluate noop with trust boundary then accept temporarily
noop_path = ART / "noop_candidate.py"
noop_path.write_text(noop)
noop_eval = evaluate_candidate_file(noop_path, seeds=[0], max_steps=5, evidence_dir=evdir)
reg.accept(nrec.strategy_id, notes="temporary")
rolled = reg.rollback()

# --- Deterministic replay of active strategy (trusted in-process for accepted only) ---
active = reg.active()
src = reg.get_source(active.strategy_id)
fn = load_select_action_from_source(src)
ep1 = run_shared_policy_episode(select_action=fn, strategy_source=src, seed=7, max_steps=20)
ep2 = run_shared_policy_episode(select_action=fn, strategy_source=src, seed=7, max_steps=20)
assert ep1.observations_sha256 == ep2.observations_sha256
assert ep1.actions_sha256 == ep2.actions_sha256
replay = {
    "seed": ep1.seed,
    "env_name": ep1.env_name,
    "steps": ep1.steps,
    "sum_reward": ep1.sum_reward,
    "total_reward": ep1.total_reward,
    "strategy_sha256": ep1.strategy_sha256,
    "observations_sha256": ep1.observations_sha256,
    "actions_sha256": ep1.actions_sha256,
    "deterministic_match": True,
    "observations": ep1.observations,
    "actions": ep1.actions,
}
(ART / "replay.json").write_text(json.dumps({k: v for k, v in replay.items() if k not in ("observations", "actions")}, indent=2))
(ART / "replay_full.json").write_text(json.dumps(replay, indent=2))
html = render_episode_html(replay, ART / "trajectory.html")

# --- Fail-closed verification ---
orig = iso.docker_available
iso.docker_available = lambda: IsolationStatus(False, "none", "phase1a simulated down")
fail_closed_ok = False
try:
    require_isolation_for_untrusted(trusted_fixture=False)
except IsolationUnavailableError:
    fail_closed_ok = True
finally:
    iso.docker_available = orig

summary = {
    "phase": "1A",
    "decision_on_generated": decision,
    "incumbent_score": inc_score,
    "generated_score": gen_score,
    "active_strategy_id": reg.active().strategy_id,
    "rollback_to": rolled.strategy_id,
    "trust_boundary": inc_eval["trust_boundary"],
    "fail_closed_ok": fail_closed_ok,
    "replay_deterministic": True,
    "visualization": str(html),
    "registry_index": str(reg.index_path),
}
(ART / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
assert fail_closed_ok
print("PHASE1A_VERTICAL_SLICE_OK")
PY

echo "DONE" | tee -a "$ART/run.txt"
