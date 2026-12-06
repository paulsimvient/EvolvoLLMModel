# P1 — Architectural consolidation

**Branch:** `research/unified-openevolve-discovery`  
**P0 closed at:** `9d114453c6098d4dff8e2a859a11baa423c7d4b8`  
**Constraint:** Do not expand the sorting benchmark or introduce new evolutionary frameworks, databases or visualization stacks.

## Objective

Establish authoritative discovery contracts, keep one selected experiment/candidate across World / Computational Engineering / Experimental Evidence, and distinguish **evolutionary search** (native OpenEvolve) from **independent LLM sampling** under the same evaluator and evidence rules.

## Authoritative contracts

| Contract | Identity | Authoritative fields |
|----------|----------|----------------------|
| Experiment | `run_id` (`sort-oe-*` / `sort-llm-*` / `scalar-oe-*`) | `benchmark_id`, `condition` (`evolutionary` \| `llm_sample`), model, budget, input hashes |
| Artifact | relative path under the run directory | size, SHA-256 in terminal inventory |
| Evaluation | evaluator attempt line / native program record | `source_sha256`, metrics, error |
| Observation | trusted replay case | input / expected / output; inspection partitions are not held-out fitness |
| Lineage | native `parent_id` only when recorded | never inferred |
| Evidence | terminal seal `content_sha256` | dispositions; seal pointer under `sealed/` only |

## Selection model

One workbench selection owns: protocol (`discovery`) + run + candidate + observation index. Perspectives render the same selection; they do not fork independent experiment state.

## Comparative conditions

| Condition | Engine | Claim boundary |
|-----------|--------|----------------|
| `evolutionary` | Native OpenEvolve | Compactness improvement only if sealed dispositions record it |
| `llm_sample` | Independent chat proposals, same sorting evaluator | Not evolutionary search; no fabricated lineage |

Both conditions reuse `discovery_evidence` sealing and the existing sorting evaluator / independent verifier / 19-CE reference. HOLD boundaries unchanged.

## Non-goals

- New sorting fitness objectives or wider wire counts
- New evolutionary frameworks or UI frameworks
- Lifting `/api/math/discover` or untrusted policy execution
