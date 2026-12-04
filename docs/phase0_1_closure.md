# Phase 0.1 Corrective Closure

**Project:** EvoStrategy  
**Date:** 2026-12-04  
**Status:** Submitted for independent re-review. **Phase 1 still blocked.**  
**Scope:** Resolve Phase 0 blockers only — integrated OpenEvolve↔MPE2 feasibility, fail-closed isolation, outcome semantics, reproducibility.

**Content commit:** `15f7703` (full SHA in `artifacts/phase0_1/PHASE0_1_SHA.txt`).

Architecture remains frozen (v1.2). CoAgentics unmodified. No additional container runtime or infrastructure introduced.

---

## 1. Disposition vs Phase 0 gates

| Gate | Phase 0 | Phase 0.1 |
|------|---------|-----------|
| Architecture | Accepted | Unchanged |
| Integrated executable learning | Not demonstrated | **Demonstrated** (bounded) |
| Untrusted-code isolation | Not demonstrated | **Demonstrated** (fail-closed Docker via Colima) |
| Phase 0 technical acceptance | Withheld | Awaiting re-review |
| Phase 1 | Blocked | Still blocked |

---

## 2. Supported local container runtime (Apple Silicon)

**Colima is the supported local container runtime for EvoStrategy on Apple Silicon.**

| Item | Value | Artifact |
|------|-------|----------|
| Runtime | Colima **0.10.3** (`git commit 00f6c297…`) | `artifacts/phase0_1/runtime_colima.json` |
| VM | macOS Virtualization.Framework, **aarch64** | `colima_docker_runtime.txt` |
| Colima config | cpu=2, memory=4 GiB, disk=20 GiB, runtime=docker, mountType=**virtiofs** | `colima_default.yaml` |
| Docker context | **`colima`** (socket `~/.colima/default/docker.sock`) | `runtime_colima.json` |
| Docker client | **29.10.1** (darwin/arm64) | same |
| Docker server | **29.5.2** (linux/arm64, via Colima) | same |

No second runtime (Docker Desktop, Podman, etc.) is required for Phase 0.1. Docker Desktop may coexist on the host; the active context used for verification is **Colima**.

### Container availability ≠ verified execution isolation

| Concept | Meaning in this package |
|---------|-------------------------|
| **Container availability** | `docker info` succeeds against the Colima socket. Necessary, not sufficient. |
| **Verified execution isolation** | Untrusted candidates run only through hardened `docker run` (see §3) with recorded negative tests. Fail-closed if the daemon/isolation gate is unavailable. |

Code path: `src/evostrategy/security/isolation.py`.

---

## 3. Evaluator container and isolation controls

**Image:** `evostrategy-phase01-evaluator:latest`  
**Image Id / digest:** `sha256:35ace12d671b8b20b3231af1f2d56dbbb0dac067c640cf3a59262a12363455e2`  
**Dockerfile:** `experiments/phase0_1_openevolve_mpe2/Dockerfile.evaluator`  
**Trusted harness (in image):** `/trusted/trusted_mpe2_eval.py`  
**Inspect JSON:** `artifacts/phase0_1/evaluator_image_inspect.json`

### Resource restrictions and network isolation (every untrusted eval)

| Control | Setting |
|---------|---------|
| Network | `--network none` |
| Root FS | `--read-only` |
| Tmp | `--tmpfs /tmp:rw,noexec,nosuid,size=64m` |
| Memory | `--memory 512m` |
| CPU | `--cpus 1.0` |
| PIDs | `--pids-limit 256` |
| Privileges | `--security-opt no-new-privileges` |
| Capabilities | `--cap-drop ALL` |
| Workdir mount | bind-mount under `$HOME/.cache/evostrategy_docker_work` only (Colima cannot see host `/tmp`) |

### Actual container execution command

Recorded verbatim: `artifacts/phase0_1/exact_docker_run_command.txt`  
Constructed by `run_untrusted_policy_file_in_docker()` in `isolation.py`.

### Negative security tests

`artifacts/phase0_1/negative_security_tests.json` — **pass: true**

| Test | Result |
|------|--------|
| Hardened policy eval (positive) | OK |
| Network egress (`urllib` → 1.1.1.1) | **Blocked** (`Network is unreachable`) |
| Host `/Users` visibility | **Absent**; only `/work` mount visible |
| Fail-closed when Docker unavailable | **Raises** `IsolationUnavailableError`; no subprocess fallback |

Fail-closed demo (including trusted-fixture exception): `artifacts/phase0_1/fail_closed_demo.json`.

**Claim limit:** These controls are a hardened baseline with recorded negative checks. They are not a claim of unbreakable sandboxing.

---

## 4. Integrated experiment (bounded)

**Config:** `experiments/phase0_1_openevolve_mpe2/config.yaml`  
**Engine:** OpenEvolve 0.4.1, full-rewrite, 3 iterations, seed 42  
**Model:** `qwen2.5-coder:7b` via Ollama (`http://localhost:11434/v1`), temp 0.7, max_tokens 2048  
**Env:** MPE2 `simple_tag_v4` (PettingZoo Parallel), seeds `0,1,2`, max_steps 25  
**Isolation:** every untrusted candidate evaluated inside the Colima-backed evaluator image above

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
Incumbent isolated eval: `artifacts/phase0_1/incumbent_isolated_eval.json`

**No fitness improvement claimed.** Feasibility only.

---

## 5. Outcome semantics

`src/evostrategy/outcomes/` distinguishes process completion, generation, syntax, execution, evaluation, acceptance, improvement, and `experiment_pass`.

A zero process exit code alone does **not** imply PASS. This run: process completed **and** ≥1 valid generated candidate evaluated under isolation → `experiment_pass`.

---

## 6. Reproduction

```bash
# Prerequisites: Colima (supported on Apple Silicon) + Ollama qwen2.5-coder:7b
colima start   # if not already running
docker context use colima
./scripts/phase0_1_build_evaluator_image.sh
./scripts/phase0_1_fail_closed_demo.sh
./scripts/phase0_1_run_integration.sh
```

Exact commands: `artifacts/phase0_1/EXACT_COMMANDS.md`  
Dependency pins: `artifacts/phase0_1/requirements-phase0_1-freeze.txt`  
Full freezes: `requirements-*-freeze.txt`  
Git bundle: `artifacts/phase0_1/EvoStrategy_phase0_1.bundle`  
Source identity: `artifacts/phase0_1/PHASE0_1_SHA.txt`

---

## 7. Documentation corrections (already applied)

- Strategy interface: MiniGrid-first baseline removed (`docs/strategy_interface.md`).
- Ablation: sealed acceptance reserved; no repeated sealed inspection (`docs/evaluation_protocol.md`).
- Security model: fail-closed for untrusted code; Colima recorded as supported Apple Silicon runtime.

---

## 8. Stop condition

This package addresses the identified Phase 0 blockers and records Colima as the supported local runtime. No Phase 1 work, no architecture reopen, no CoAgentics changes, no additional container infrastructure.
