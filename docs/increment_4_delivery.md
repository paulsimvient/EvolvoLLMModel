# Increment 4 — OpenEvolve program lineage delivery

**Branch:** `feature/studio-v06-geospatial`  
**Prerequisite Increment 3 commit:** `0d5e15b1693077dd99384eb678877619b9ed6ae3`  
**Increment 4 commit:** `f843983828e45564e671aa862f58c58ea8483eb6`

## Scope delivered

First-class **Program lineage** workspace inside the existing React Studio.

| Requirement | Status |
|---|---|
| Native OpenEvolve checkpoint ingestion | Done |
| Unique programs + repeated checkpoint membership (deduped, not discarded) | Done |
| Best-program pointers, parent relationships, evaluation results | Done |
| Conflict detection (no silent pick-one) | Done |
| Missing-parent reporting | Done |
| Malformed JSON / type validation | Done |
| Evaluation statuses: successful/failed/partial/unknown/not_evaluated | Done |
| Failed evaluations retained with diagnostics | Done |
| Static structural analysis (AST; no execution) | Done |
| Native OE complexity vs independent structural measurements distinguished | Done |
| Model inspector + parent/child diff + lineage on iteration axis | Done |
| HOLD — no import/compile/run of archived programs | Preserved |
| No CoAgentics / main / CUI / new app | Preserved |

## Files changed (this increment)

- `src/evostrategy/studio/lineage_inventory.py`
- `src/evostrategy/studio/app.py` (`/api/lineage/*`)
- `frontend/src/workspaces/LineageWorkspace.tsx`
- `frontend/src/workspaces/AnalysisWorkspace.tsx`
- `frontend/tests/studio_smoke.spec.ts`
- `tests/test_lineage_inventory.py`
- `.github/workflows/studio-corrective.yml`
- `artifacts/studio/increment_4_lineage_screenshot.png`
- `docs/increment_4_delivery.md`

## Actual inventory results (measured locally)

| Metric | Value |
|---|---|
| observation_count | 19 |
| unique_program_count | 9 |
| repeated_checkpoint_membership_count | 6 |
| missing_parents | 0 |
| conflicts | 0 |
| evaluation successful | 6 |
| evaluation failed | 3 |
| runs scanned | `openevolve_full_rewrite_run`, `openevolve_diff_run`, `openevolve_mpe2_run` |

## Dependency versions

Lineage analysis uses the Python standard library (`ast`, `json`, `hashlib`, `difflib`) only for static inspection. Studio runtime deps unchanged from Increment 3 (numpy 2.5.5, scipy 1.18.1).

## Tests executed

| Suite | Result |
|---|---|
| `tests.test_lineage_inventory` | **7 passed**, 0 failed, 0 skipped |
| `tests.test_evolution_experiments` (regression) | **5 passed** |
| Playwright `studio_smoke.spec.ts` (live :8765) | **5 passed**, 0 failed, 0 skipped |

## Screenshot

`artifacts/studio/increment_4_lineage_screenshot.png`

## Known limitations

- Ancestry uses recorded `parent_id` only; no manufactured generations or descendants.
- Structural metrics are parse-time counts, not intelligence scores.
- Source text is returned as JSON strings for display; clients must treat it as untrusted text (React text nodes used in Studio UI).
- Independent scientific acceptance of maritime / OpenEvolve tracks remains pending.
