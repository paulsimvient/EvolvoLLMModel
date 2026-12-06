# P1 — Architectural consolidation

**Branch:** `research/unified-openevolve-discovery`  
**Baseline:** `ad0db7b1f8d2d02c7fe80e57784b41276fd1347b`  
**P0 closed at:** `9d114453c6098d4dff8e2a859a11baa423c7d4b8`  
**Constraint:** Do not expand sorting-network research. Preserve P0 evaluator, diagnostic evidence and terminal publication. No new database or application framework.

## Objective

Authoritative discovery contracts, one shared execution lifecycle, persistent unified workspace selection, consolidated artifact/lineage identity, and a recorded comparative methodology snapshot. OpenEvolve remains the primary discovery engine; independent sampling is an experimental control.

## Domain contracts (`discovery_contracts.py` ↔ `discoveryContracts.ts`)

| Concept | Identity | Notes |
|---------|----------|-------|
| Experiment definition | `sorting_network_compactness_v1` / `scalar_expression_control_v1` | One definition, multiple conditions and replicated runs |
| Experimental condition | `seed_reference` · `known_reference_19` · `llm_sample` · `evolutionary` | References are not launchable jobs |
| Experiment run | `sort-oe-*` / `sort-llm-*` / `scalar-oe-*` | Condition inferred from prefix |
| Computational artifact | content-addressed `content:<sha256>` | Identical source → one content identity |
| Candidate evaluation | `evaluation:(attempt\|native\|reference):…` | Distinct from content and native IDs |
| Observation | trusted replay case | Inspection partitions ≠ held-out fitness |
| Recorded lineage | native `parent_id` only when recorded | Never fabricated for independent samples |
| Evidence snapshot | terminal seal `content_sha256` | Inventory before seal (P0) |
| Scientific assessment | disposition fields | Acceptance never inferred from best pointer alone |

## Shared execution lifecycle (`discovery_lifecycle.py`)

Adapters `scalar_openevolve.py` and `comparative_llm_sample.py` supply engine workers only. Job table, launch coordination, inventory, status and terminal publication are shared. Malformed samples, generation failures and incomplete runs remain in the ledger; subsequent evaluations continue where appropriate. Existing execution HOLD restrictions are unchanged.

## Persistent unified workspace

`workbenchStore.discoverySelection` persists experiment / condition / run / candidate / evaluation / observation / evidence seal across perspectives and reopen. Restored identities are revalidated via `/api/discovery/selection/validate`. World, Computational Engineering and Experimental Evidence consume the same selection. No second workspace.

## Artifact and lineage interpretation

`discovery_evidence.detail` attaches content, evaluation and native identities and a content→evaluation index. Evolutionary ancestry vs independent proposal records are distinguished by run condition. UI labels: Native OpenEvolve, Independent LLM sampling, Original seed, Known 19-CE Batcher reference.

## Comparative methodology (`comparative_experiment.py`)

Reference conditions (seed, known 19-CE) plus runnable LLM sample and OpenEvolve. Records model digest, prompts, inference settings, model calls, token usage where available, evaluation attempts and elapsed time. OpenEvolve iteration count is not equated with independent sample count. Live diagnostic packages under `artifacts/review/sorting-comparison-*` do **not** claim evolutionary advantage.

## Non-goals / deferred to P2

- Persistent computational knowledge store
- Richer standalone computational representations
- New sorting fitness objectives or wire counts
- New evolutionary frameworks or UI frameworks
- Lifting `/api/math/discover` or untrusted policy execution
