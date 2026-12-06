# Increment 13 — Independent acceptance matrix

**Source revision (baseline):** `98258f2c3e6ac306ff085885aea0c28fb5ed0803`  
**Issue register:** `docs/increment_13_issues.json`  
**CI ≠ scientific acceptance.** Decisions below use local/CI verification evidence.

| ID | Requirement | Component | Method | Result | Artifact | Revision | Limitation | Decision |
|----|-------------|-----------|--------|--------|----------|----------|------------|----------|
| A13-01 | Repository inventory exists | docs + JSON | Measured LOC/routes | PASS | `increment_13_inventory.json`, architecture audit | post-baseline | Snapshot at audit time | PASS |
| A13-02 | Dependency / duplication review | studio modules | Import graph + ARCH-13-01 fix | PASS | architecture audit | post-baseline | Large modules remain | PASS |
| A13-03 | Model identity registry | documented models | Consolidate existing IDs | PASS | scientific review §registry | post-baseline | Not a runtime DB | PASS |
| A13-04 | Homogeneous discuss mean conserved | collective_game | Seeds 0–31 discuss×12 | 32/32 | scientific review | local Python 3.14 | Synthetic model only | PASS |
| A13-05 | Homogeneous control matches v1 | collective_diversity | Unit bit-match | PASS | `test_collective_game` | post-baseline | — | PASS |
| A13-06 | Diverse conditions skip duplicate simulate | collective_diversity | Mock assert | PASS | ARCH-13-01 test | post-baseline | — | PASS |
| A13-07 | Inc11 validation protocol reproducible | collective_validation | `run_protocol` + archive tests | PASS | CI scientific-unit + archive | CI | Shared RNG semantics | PASS |
| A13-08 | Counterexample semantics retained | validation report | Archive overview | 69 cases | archive tests | — | Not accuracy proof | PASS |
| A13-09 | Evolution seed-42 reference | evolution_experiments | Run+verify | Matches −1.517… / 264 nfev | scientific review | local | Env may differ bit-for-bit | PASS |
| A13-10 | Reject resealed inconsistent evolution | load_experiment | Adversarial unit | PASS | EVID-13-01 | post-baseline | — | PASS |
| A13-11 | Reject silent legacy downgrade | validate_experiment | Adversarial unit | PASS | EVID-13-02 | post-baseline | Genuine legacy still readable | PASS |
| A13-12 | Archive read-only | collective_archive | Patched no-sim tests | PASS | `test_collective_archive` | — | Authenticity unverified | PASS |
| A13-13 | Verification layers visible | ValidationWorkspace | Playwright | PASS | smoke + screenshot | post-baseline | — | PASS |
| A13-14 | Analysis surface coherence | AnalysisWorkspace | Playwright tabs | PASS | smoke | post-baseline | Three surfaces remain | PASS |
| A13-15 | Campaign seal/execute/inspect | campaigns | Playwright + unit | PASS | smoke | — | No auto-resume | PASS |
| A13-16 | Maritime passive / synthetic | geo maritime | Existing unit + UI label | PASS | world smoke | — | Not physical validation | PASS |
| A13-17 | OpenEvolve HOLD | math_discovery | 403 + inventory HOLD | PASS | smoke + hold tests | — | Programs inert | PASS |
| A13-18 | Startup stale-asset rebuild | start.sh | Code review | PASS | `scripts/start.sh` | — | Requires npm locally | PASS |
| A13-19 | Performance baseline recorded | ops | Local measurements | PASS | performance doc | local host | Not CI machines | PASS |
| A13-20 | Main / CoAgentics unchanged | policy | Process constraint | PASS | delivery report | — | — | PASS |
| A13-21 | Cross-platform bit-identical RNG | collective | Not claimed | NOT APPLICABLE | scientific review | — | Same-language RNG only | NOT APPLICABLE |
| A13-22 | Empirical human-group validity | collective | Out of scope | NOT APPLICABLE | limitations | — | Synthetic only | NOT APPLICABLE |
| A13-23 | Browser request race exhaustive matrix | frontend | Targeted AbortController patterns exist | PARTIAL | code review | — | Not every race instrumented | PARTIAL |
| A13-24 | CI three jobs green after push | workflows | GitHub Actions | PASS (all three jobs) | [run 47650453785](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47650453785) | `6ee3850` | CI≠scientific acceptance | PASS |

## Acceptance decision (engineering)

See `docs/increment_13_delivery.md` for the final platform decision after CI confirmation.
