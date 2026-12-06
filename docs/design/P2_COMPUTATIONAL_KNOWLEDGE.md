# P2 — Persistent computational knowledge

**Branch:** `research/unified-openevolve-discovery`  
**P1 baseline:** `40a0e1b3d131d9a2f6bb0a283c12cd66d65d7f6d`  
**Constraint:** Do not expand the sorting benchmark. No new workspace, evolutionary framework, database or simulator. Preserve P0 seals and P1 lifecycle/HOLD.

## Objective

Establish persistent, scientifically characterized computational knowledge inside the unified EVOStrategy architecture, with a richer bounded representation for standalone mathematical / data-processing research and a qualified lossless reconstruction experiment.

## Domain extensions

| Concept | Identity |
|---------|----------|
| Persistent artifact | `ck-<source_sha256>` (content-addressed; run-independent) |
| Content identity | `content:<sha256>` (unchanged from P1) |
| Evaluation identity | `evaluation:(attempt\|native\|reference):…` |
| Scientific status | `reference_knowledge` · `proposed_artifact` · `evolutionary_discovery` · `independently_verified` · `scientifically_accepted` |
| New experiment | `lossless_reconstruction_efficiency_v1` (`compression`) |

Artifacts preserve source, computational contract, structural characteristics, provenance, validation evidence and explicit scientific limitations.

## Storage

`artifacts/studio/computational-knowledge/` via existing `evidence_integrity.atomic_record` (exclusive publication). No database.

## Lossless compression experiment

Bounded codec literal:

```python
def codec():
    return {"version": 1, "pipeline": [{"op": "rle"}]}
```

Allowed ops: `identity`, `rle`, `nibble_pack`. Exact reconstruction of fixed synthetic fixtures is required before efficiency credit. Independent verifier reimplements encode/decode without importing the trusted runtime.

Conditions: identity seed, known RLE reference, independent LLM sampling, native OpenEvolve.

## Workspace

Discovery workbench consumes the same selection model with `knowledge_artifact_id`. World / Engineering / Evidence share context. Knowledge catalog is not a second workspace.

## Non-goals (P3)

Computational composition and broader generalization.
