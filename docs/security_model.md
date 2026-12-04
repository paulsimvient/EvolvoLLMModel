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
