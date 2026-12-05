# EvoStrategy

Adaptive executable agent intelligence for **abstract multi-agent swarm simulation**.

Independent repository. Intended for eventual CoAgentics integration. **CoAgentics is not modified in this project phase.**

## Status

- Phase 0.1 integration feasibility: **accepted**
- Evaluation integrity trust boundary: **implemented** (Phase 1A)
- Phase 1A vertical slice: `artifacts/phase1a/` + `scripts/phase1a_vertical_slice.sh`
- Design intent (frozen): `docs/design_intent_phase1.md`
- CoAgentics: unchanged

## Frozen demonstration stack

- PettingZoo Parallel + **MPE2 `simple_tag`** (primary)
- OpenEvolve (provisional evolution engine)
- OpenSpiel (verification only)
- MAgent2 (deferred scale track)
- **Colima / Docker** — supported local isolation runtime (Apple Silicon)

## Design principle

Intelligence is a persistent, inspectable computational artifact (executable strategies shared across lightweight agents). See `docs/design_intent_phase1.md`.

## Scope constraints

Abstract, non-operational simulations only. No real-world targeting, weapons, operational planning, or autonomous engagement capabilities.

## EvoStrategy Studio 0.6

Map-centered high-fidelity research workbench (`docs/studio.md`):

- Fictional Kuroshima Channel maritime lab (MapLibre + pyproj) — independent track
- OpenEvolve / Ollama mathematical discovery — independent track
- OpenSpiel / SciPy reference analysis
- Generated-code MPE2 evaluation remains on **HOLD**

**Supported startup:**

```bash
./scripts/start.sh    # → http://127.0.0.1:8765/
```

Increments 0–1 delivery: `docs/increment_0_1_delivery.md`.

## Docs

Start at `docs/phase0_1_closure.md` (current review gate), then `docs/design_intent_phase1.md`, then `docs/studio.md`.
