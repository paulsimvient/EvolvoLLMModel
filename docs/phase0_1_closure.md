# Phase 0.1 Corrective Closure

**Project:** EvoStrategy  
**Date:** 2026-12-04  
**Status:** Submitted for independent re-review. **Phase 1 still blocked.**  
**Scope:** Resolve Phase 0 blockers only — integrated OpenEvolve↔MPE2 feasibility, fail-closed isolation, outcome semantics, reproducibility.

**Content commit:** `15f7703` (full SHA in `artifacts/phase0_1/PHASE0_1_SHA.txt`).

Architecture remains frozen (v1.2). CoAgentics unmodified.

---

## 1. Disposition vs Phase 0 gates

| Gate | Phase 0 | Phase 0.1 |
|------|---------|-----------|
| Architecture | Accepted | Unchanged |
| Integrated executable learning | Not demonstrated | **Demonstrated** (bounded) |
| Untrusted-code isolation | Not demonstrated | **Demonstrated** (fail-closed Docker) |
| Phase 0 technical acceptance | Withheld | Awaiting re-review |
| Phase 1 | Blocked | Still blocked |

---

## 2. Integrated experiment (bounded)

**Config:** `experiments/phase0_1_openevolve_mpe2/config.yaml`  
**Engine:** OpenEvolve 0.4.1, full-rewrite, 3 iterations, seed 42  
**Model:** `qwen2.5-coder:7b` via Ollama (`http://localhost:11434/v1`), temp 0.7, max_tokens 2048  
**Env:** MPE2 `simple_tag_v4` (PettingZoo Parallel), seeds `0,1,2`, max_steps 25  
**Isolation:** every untrusted candidate evaluated inside `evostrategy-phase01-evaluator:latest`

### Results

| Metric | Value |
|--------|-------|
| LLM candidates generated | 3 |
| Syntax OK | 3/3 |
| Isolated execution OK | 3/3 (`isolation=docker`) |
| Trusted env evaluation OK | 3/3 |
| Accepted improvement | **No** |
| Incumbent retained | **Yes** |
| `experiment_pass` | **true** |

Machine-readable: `artifacts/phase0_1/outcome_classification.json`  
Raw log: `artifacts/phase0_1/integration_run.txt`  
Candidates: `artifacts/phase0_1/candidates/`

**No fitness improvement claimed.** Feasibility only.

---

## 3. Security disposition

- Untrusted generated Python **must not** run via ordinary host subprocess when isolation is unavailable.
- `require_isolation_for_untrusted()` raises `IsolationUnavailableError` (fail closed).
- Explicit `trusted_fixture=True` remains allowed for manually reviewed fixtures.
- Demo: `artifacts/phase0_1/fail_closed_demo.json` (`pass: true`).
- Hardening: `--network none`, `--read-only`, `--cap-drop ALL`, `no-new-privileges`, mem/CPU/pids limits.
- Bind-mount workdirs use `$HOME/.cache/evostrategy_docker_work` (Colima cannot see `/tmp`/`/var/folders`).
- **Claim limit:** this is a hardened baseline, not a proof of unbreakable sandboxing.

Code: `src/evostrategy/security/isolation.py`

---

## 4. Outcome semantics

`src/evostrategy/outcomes/` distinguishes process completion, generation, syntax, execution, evaluation, acceptance, improvement, and `experiment_pass`.

A zero process exit code alone does **not** imply PASS. This run: process completed **and** ≥1 valid generated candidate evaluated under isolation → `experiment_pass`.

---

## 5. Reproduction

```bash
# Prerequisites: Docker (or Colima), Ollama with qwen2.5-coder:7b
./scripts/phase0_1_build_evaluator_image.sh
./scripts/phase0_1_fail_closed_demo.sh
./scripts/phase0_1_run_integration.sh
```

Exact commands, config, seeds, and model settings are in the experiment directory and artifacts above.

Dependency pins: `artifacts/phase0_1/requirements-phase0_1-freeze.txt`  
Full host freezes: `requirements-*-freeze.txt` in the same folder.  
Evaluator image id: `artifacts/phase0_1/evaluator_image_id.txt`  
Content hashes: `artifacts/phase0_1/CONTENT_SHA256.txt`  
Git bundle: `artifacts/phase0_1/EvoStrategy_phase0_1.bundle` (see `PHASE0_1_SHA.txt`)

---

## 6. Documentation corrections (already applied)

- Strategy interface: MiniGrid-first baseline removed (`docs/strategy_interface.md`).
- Ablation: sealed acceptance reserved; no repeated sealed inspection (`docs/evaluation_protocol.md`).
- Security model / open questions: fail-closed for untrusted code.

---

## 7. Stop condition

This package addresses the identified Phase 0 blockers. No Phase 1 work, no architecture reopen, no CoAgentics changes.
