# Security Model — Phase 0

**Status:** Design requirements + assessed gaps. Isolation not yet implemented or penetration-tested.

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

Docker daemon was not running on the assessment host; AlphaEvolve/OpenAlpha container paths were **not** executed. Security tests remain deferred to Phase 1 (`tests/security/`).


## Phase 0.1 correction — fail closed for untrusted code

**Disposition (mandatory):**

- Arbitrary / LLM-generated Python is **untrusted**.
- Untrusted code may execute **only** when an adequate isolation mechanism is available (hardened container: network disabled, read-only root where applicable, dropped capabilities, CPU/memory/pids/timeouts).
- If adequate isolation is **unavailable**, generated-code execution must **fail closed** (refuse to run). Do **not** fall back to an ordinary host subprocess for untrusted code.
- A conventional subprocess is **not** adequate isolation for untrusted generated programs.
- **Trusted, manually reviewed fixtures** (explicitly labeled `trusted_fixture: true` in experiment metadata) may execute outside the generated-code isolation boundary for connectivity tests only.
- Do not claim a container or subprocess is “secure” merely because it exists; document actual controls applied and residual risk.
