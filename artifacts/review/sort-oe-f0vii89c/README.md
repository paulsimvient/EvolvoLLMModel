# Independent review export — `sort-oe-f0vii89c`

This bundle preserves the genuine native OpenEvolve sorting-network experiment
`sort-oe-f0vii89c` without retrospectively rewriting its terminal seal to the newer
inventory schema.

## Contents

- `original_artifacts/` — copies of manifest, inputs, best program, checkpoints,
  evaluator ledger, logs, and the original sealed record
- `terminal_seal_original.json` — verbatim terminal seal
- `sanitized_manifest.json` — manifest with trimmed nested verifier payload
- `verification_assessment.json` — P0.6–P0.10 dispositions computed as a
  **subsequent assessment** (does not replace the terminal seal)
- `FINDINGS.json` — actual counts and non-claims

## Actual findings

| Quantity | Value |
|----------|-------|
| Evaluator attempts | 4 |
| Valid evaluations | 3 |
| Invalid evaluations | 1 |
| Unique native program IDs | 4 |
| Fitness trajectory (combined_score) | [1.5625, 0.3125, 0.0, 0.3125] |
| Seed comparators | 28 |
| Known reference comparators | 19 |
| Native best comparators | 28 |
| Improved vs seed | False |
| Improved vs known reference | False |
| Scientific acceptance | `not_accepted` |

**No evolutionary compactness improvement is claimed.** An unsuccessful search
remains scientifically acceptable evidence.
