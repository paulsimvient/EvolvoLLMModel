# Increment 13 — Delivery report

## Baseline

| Item | Value |
|------|-------|
| Branch | `feature/studio-v06-geospatial` |
| Initial SHA | `98258f2c3e6ac306ff085885aea0c28fb5ed0803` |
| Final SHA | `6ee3850b1121a00592e8c09999eaade0b32eafba` |
| Protected main | `baecd00a2e20a49d84a936de4d5f53adf1c8501f` (unchanged) |
| CoAgentics | unchanged |
| Generated-code HOLD | intact (`/api/math/discover` → 403) |

## Objective delivered

Architectural consolidation and independent scientific acceptance review — not a new product surface. Critical evidence integrity gaps closed; duplicate diversity simulation removed; Analysis verification layers clarified; documentation and acceptance matrix produced.

## Commits

See git history after push. Intended reviewable sequence:

1. Evidence integrity + diversity ARCH fix + adversarial tests  
2. Frontend Analysis/Validation consistency + Playwright coverage  
3. Audit / scientific / performance / acceptance / delivery documentation + inventory  

## Critical / high findings

| ID | Severity | Status |
|----|----------|--------|
| EVID-13-01 resealed inconsistent evolution load | critical | **resolved** |
| EVID-13-02 silent legacy downgrade | high | **resolved** |
| TRUST-13-01 HOLD boundary | high | **accepted boundary** (preserved) |
| ARCH-13-01 duplicate simulate | medium | **resolved** |
| UI-13-01 Analysis surfaces | medium | **resolved** |
| SCI-13-01 shared RNG | low | accepted limitation |
| PERF-13-01 large archive payload | low | accepted limitation |

## Scientific measurements (local)

- Homogeneous discuss invariant: **32/32** seeds.  
- Validation protocol: **192/192**, 29952 agent states, 160608 checks, max err `2.84e-14`, **69** disagreement↓/group-error↑ cases.  
- Evolution seed 42: final **−1.5172613749182375**, nfev **264**, 10×24 generation observations + 24 terminal.  

## Tests

- Scientific unit suite (venv Python 3.12): **96 passed**.  
- Playwright smoke: **13 passed** (local Chromium), including Increment 13 screenshots and Analysis tabs.

## Screenshots

Under `artifacts/studio/`:

- `increment_13_agents_screenshot.png`
- `increment_13_world_screenshot.png`
- `increment_13_evolution_screenshot.png`
- `increment_13_lineage_screenshot.png`
- `increment_13_analysis_screenshot.png`
- `increment_13_campaigns_screenshot.png`
- `increment_13_validation_screenshot.png`
- `increment_13_world_narrow_screenshot.png`

## Documentation

- `docs/increment_13_architecture_audit.md`
- `docs/increment_13_scientific_review.md`
- `docs/increment_13_acceptance_matrix.md`
- `docs/increment_13_performance.md`
- `docs/increment_13_delivery.md`
- `docs/increment_13_issues.json`
- `artifacts/studio/increment_13_inventory.json`

## Acceptance decision

**Accept with specific limitations** for the documented synthetic research scope:

1. Models are synthetic; not empirical human or physical maritime validation.  
2. Content hashes prove integrity, not authenticity or scientific truth.  
3. Independent collective reference shares Python RNG semantics with production.  
4. Generated OpenEvolve source remains under HOLD (inert text).  
5. Interrupted campaigns are not auto-resumed.  
6. Frontend bundle remains large; archive payloads are full sealed reports.  
7. Cross-environment bit-identical floats are not required beyond declared tolerances.  
8. CI three-job green status confirmed for `6ee3850` (see below); documentation tip may trail by one commit.

## CI

| Job | Result |
|-----|--------|
| scientific-unit | success |
| frontend-build | success |
| playwright-live | success |

Run: https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47650453785

Do **not** automatically proceed to Increment 14.
