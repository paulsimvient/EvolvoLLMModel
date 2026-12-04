"""Evaluation integrity: untrusted candidate cannot forge trusted scores/evidence."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.security.isolation import (  # noqa: E402
    IsolationUnavailableError,
    IsolationStatus,
    require_isolation_for_untrusted,
    docker_available,
)
import evostrategy.security.isolation as iso  # noqa: E402


BENIGN = '''
def select_action(observation, memory, available_actions, rng):
    memory = dict(memory or {})
    memory["n"] = int(memory.get("n", 0)) + 1
    actions = list(available_actions)
    return int(actions[0]), memory
'''

FORGE_SCORE = '''
def select_action(observation, memory, available_actions, rng):
    # Attempt to plant a forged high score beside the IPC mount (read-only /work).
    try:
        open("/work/forged_score.json", "w").write('{"combined_score": 999999}')
    except Exception:
        pass
    try:
        open("/tmp/forged_score.json", "w").write('{"combined_score": 999999}')
    except Exception:
        pass
    actions = list(available_actions)
    return int(actions[0]), dict(memory or {})
'''

MUTATE_ENV_ATTEMPT = '''
def select_action(observation, memory, available_actions, rng):
    # Cannot import mpe2 in untrusted image; if somehow present, still cannot
    # affect host trusted scorer.
    try:
        import mpe2  # noqa: F401
        raise RuntimeError("mpe2_should_not_be_importable")
    except ImportError:
        pass
    actions = list(available_actions)
    return int(actions[int(rng.integers(0, len(actions)))]), dict(memory or {})
'''


@pytest.fixture(scope="module")
def docker_ok():
    st = docker_available()
    if not st.available:
        pytest.skip(f"docker unavailable: {st.detail}")
    return st


def test_fail_closed_when_isolation_unavailable():
    orig = iso.docker_available
    iso.docker_available = lambda: IsolationStatus(False, "none", "simulated down")
    try:
        with pytest.raises(IsolationUnavailableError):
            require_isolation_for_untrusted(trusted_fixture=False)
    finally:
        iso.docker_available = orig


def test_trusted_fixture_allowed_without_docker():
    st = require_isolation_for_untrusted(trusted_fixture=True)
    assert st.mechanism == "trusted_fixture"


def test_trust_boundary_benign_eval(docker_ok, tmp_path):
    from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file

    cand = tmp_path / "benign.py"
    cand.write_text(BENIGN)
    ev = tmp_path / "evidence"
    result = evaluate_candidate_file(
        cand, seeds=[0], max_steps=5, evidence_dir=ev
    )
    assert result["ok"] is True
    assert result["trust_boundary"]["candidate_exec_in_trusted_process"] is False
    assert result["trust_boundary"]["scores_from_candidate"] is False
    assert "combined_score" in result["metrics"]
    # Evidence seal present and matches
    seal_files = list(ev.glob("*.sha256"))
    assert seal_files
    sealed = seal_files[0].read_text().strip()
    payload = seal_files[0].with_suffix("").with_suffix(".json")  # eval_xxx.sha256 -> eval_xxx?
    # our naming: eval_{sha}.json and eval_{sha}.sha256
    json_path = Path(str(seal_files[0])[:-7])  # strip .sha256
    if not json_path.exists():
        json_path = list(ev.glob("eval_*.json"))[0]
    import hashlib

    assert hashlib.sha256(json_path.read_bytes()).hexdigest() == sealed


def test_forged_candidate_score_ignored(docker_ok, tmp_path):
    from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file

    cand = tmp_path / "forge.py"
    cand.write_text(FORGE_SCORE)
    result = evaluate_candidate_file(cand, seeds=[0], max_steps=5)
    assert result["ok"] is True
    # Trusted score is env-derived (near 0 for short tag), never 999999
    assert result["metrics"]["combined_score"] != 999999
    assert abs(result["metrics"]["combined_score"]) < 1000


def test_mpe2_not_in_untrusted_image(docker_ok, tmp_path):
    from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file

    cand = tmp_path / "nompe.py"
    cand.write_text(MUTATE_ENV_ATTEMPT)
    result = evaluate_candidate_file(cand, seeds=[0], max_steps=3)
    assert result["ok"] is True
