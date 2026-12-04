# Security Model — Phase 0 / 0.1

**Status (Phase 0.1):** Fail-closed hardened Docker isolation implemented and exercised on Apple Silicon via **Colima** (supported local container runtime). Residual risk remains; not a claim of unbreakable sandboxing.

**Status (Phase 0 baseline):** Design requirements + assessed gaps. Early Phase 0 could not execute containers (daemon down).

## Threat model (generated strategies)

Generated programs are **untrusted**. Threats include:

- Host filesystem reads/writes (secrets, source, acceptance tests)
- Network exfiltration or LLM key theft
- Escape to Docker socket / privilege escalation
- Infinite loops / resource exhaustion
- Tampering with evaluator, hidden tests, or deployment APIs
- Returning fabricated fitness scores
- Cross-agent state leakage (future multi-agent)

## Controls (required)

| Control | Phase 1 plan | Verified elsewhere |
|---------|--------------|--------------------|
| Network isolation | Container `--network none` | AlphaEvolve / OpenAlpha patterns |
| Filesystem jail | Read-only root; mount only candidate + obs/action IPC | AlphaEvolve |
| Capabilities | Drop all; no-new-privileges | AlphaEvolve |
| CPU / mem / pids / timeout / output caps | Enforce in evaluator | AlphaEvolve; CodeEvolve psutil |
| Dependency allowlist | Whitelist imports in sandbox image | Must build (OpenAlpha prompt-only is insufficient) |
| Trusted evaluator outside boundary | Yes | Spec invariant |
| Candidate scores untrusted | Recompute metrics from observations | OpenEvolve function_minimization comment (#514) |
| No secrets in LLM prompts | Synthetic/public data only | Policy |
| EVOLVE-BLOCK | Editing convention only — **not** a security boundary | Spec |

## Engine gaps (verified)

- OpenEvolve: no sandbox; soft timeouts; resource limits unimplemented.
- ShinkaEvolve / ReEvo / EvoControl: host execution.
- OpenAlpha: Docker without CPU/mem/pids; `exec` validation on host.
- Public AlphaEvolve: strong Docker template — use as reference implementation.

## Phase 0 unavailable verification

Docker daemon was not running during early Phase 0 assessment; AlphaEvolve/OpenAlpha container paths were **not** executed then.

## Phase 0.1 — supported runtime and fail-closed isolation

**Supported local container runtime (Apple Silicon):** **Colima** (verified 0.10.3) providing the Docker Engine API. Active Docker context: `colima`. See `artifacts/phase0_1/runtime_colima.json` and `docs/phase0_1_closure.md`.

**Distinguish:**

- **Container availability** — `docker info` succeeds (Colima socket up).
- **Verified execution isolation** — untrusted code runs only via hardened `docker run` with recorded controls and negative tests. Availability alone is **not** isolation.

**Disposition (mandatory):**

- Arbitrary / LLM-generated Python is **untrusted**.
- Untrusted code may execute **only** when an adequate isolation mechanism is available (hardened container: network disabled, read-only root where applicable, dropped capabilities, CPU/memory/pids/timeouts).
- If adequate isolation is **unavailable**, generated-code execution must **fail closed** (refuse to run). Do **not** fall back to an ordinary host subprocess for untrusted code.
- A conventional subprocess is **not** adequate isolation for untrusted generated programs.
- **Trusted, manually reviewed fixtures** (explicitly labeled `trusted_fixture: true` in experiment metadata) may execute outside the generated-code isolation boundary for connectivity tests only.
- Do not claim a container or subprocess is “secure” merely because it exists; document actual controls applied and residual risk.

**Phase 0.1 evidence:** `artifacts/phase0_1/negative_security_tests.json`, `fail_closed_demo.json`, `exact_docker_run_command.txt`, `evaluator_image_inspect.json`.

## Phase 1A review-stage restriction

Behavioral acceptance does not confer trust. The host source loader permits only the exact reviewed handcrafted fixture digest and an explicit fixture designation. Generated registry entries cannot be promoted automatically; historical entries are not implicitly reclassified as trusted. The worker deadline and IPC limits remain unresolved; do not treat prior Docker availability or these registry restrictions as closure of the isolation gate. No generated-code evaluation should be run pending independent resolution of these controls.

The review-stage hold is now enforced by the common isolation gate and the two experiment launchers. It cannot be overridden by Docker availability. Historical Docker tests remain historical and are explicitly skipped; a denial test is not an isolation test. See [the runtime integrity specification](phase1a_runtime_integrity_spec.md).
