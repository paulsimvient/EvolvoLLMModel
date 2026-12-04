# Implementation inventory — review baseline `60bdfe23`

**Branch:** `review/phase1a-safety-integrity`  
**Main:** `baecd00` (unchanged)  
**Draft PR:** #1  
**Method:** SOURCE_INSPECTED + TEST_EXECUTED (admin suites) + CI_CONFIRMED (run 47422554760)

## Existing functionality

| Area | Location | Notes |
|------|----------|-------|
| Execution HOLD | `isolation.require_isolation_for_untrusted`, launchers exit 78 | Denies generated exec before Docker |
| Read-only manifest audit | `scripts/review_manifest.py` | Declared path+sha256 checks |
| Read-only registry audit | `scripts/review_registry.py` | Consistency findings; no mutation |
| Admin tests | `test_review_manifest.py` (10), `test_review_registry.py` (13) | **23** distinct tests |
| CI | `.github/workflows/review-audits.yml` | Py 3.12/3.13 × 2 suites |
| Historical observations | `artifacts/review/*.json` | Must remain immutable |
| Phase 1A prototype | `src/evostrategy/*`, `artifacts/phase1a/` | On HOLD for generated eval |

## Deficiencies (remain visible; do not rewrite history)

- Historical registry: 3 nonportable source refs; 3 missing trust metadata; 3 empty metrics (`historical-registry-7bb802f4.json`).
- Manifest/registry CLIs raise on malformed input → no machine-readable failure object (to fix).
- Duplicated JSON/digest helpers across the two audit scripts.
- G08 filesystem interruption: static detection of `.index-*` only; limited live failure fixtures.
- G10: AUTHENTICATION_OUTSTANDING — commits unsigned; no reviewer signature.
- Docker-dependent historical tests skipped on this branch (correct).

## Duplication

- Digest regex / path safety / JSON unique-key loading patterns shared → consolidate into `scripts/review_common.py` without merging CLIs.

## Verification gaps (not claimed PASS)

- Independent reviewer authentication
- Crash recovery (auto-restore disabled by design)
- Sandbox effectiveness / generated execution (HOLD)
- Concurrent multi-writer registry

## Open-source reuse (no new framework)

Git, hashlib, unittest, pytest (optional historical), GitHub Actions, Colima/Moby (held), planned: Ruff, Bandit, pip-audit, GnuPG for this assignment only as review tooling.
