# P3 — Computational composition and generalization

**Branch:** `research/unified-openevolve-discovery`  
**P2 baseline:** `cdc49b30b4993b8d6b2e95881a9eb17d1436e3fa`  
**Constraint:** Reuse P0 seals, P1 lifecycle, P2 knowledge storage. No new DB/framework/workspace. HOLD preserved.

## Objective

Investigate relationships between computational capabilities, meaningful composition and generalization — distinguishing redundant rearrangements from compositions with measured behavioral benefit.

## Explicit contracts

Typed reversible transforms (`transform_runtime.TRANSFORM_CONTRACTS`): `identity`, `delta`, `rle`, `nibble_pack`, `xor_const`, `frame`. Domain/codomain are `bytes`; composition is type-checked. Representation beyond named P2 codec lists: parameterized transforms with overhead models.

## Novelty kinds

| Kind | Meaning |
|------|---------|
| Syntactic | Source SHA differs |
| Structural | Normalized composition fingerprint differs |
| Behavioral | Encoded bytes differ on development fixtures |

Identity-padded RLE is **experimentally equivalent** to RLE (redundant rearrangement). Delta∘RLE is structurally distinct; benefit requires exact reconstruction + measured ratios.

## Partitions

- **Development** — fitness / search only  
- **Assessment** — post-run generalization only; never enters `combined_score`

Header overhead (`frame`, nibble length prefix) is recorded in metrics.

## Knowledge reuse

Hand-authored typed compositions are seeded into the P2 catalog with `reusable_in_subsequent_research` provenance for later selection as baselines.

## Engines

Native OpenEvolve (`cx-oe-*`) primary; independent LLM sampling (`cx-llm-*`) control; known references non-evolutionary.
