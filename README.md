# EvoStrategy

**Agent-centered structural learning:** investigate how changes to code-based computational policy representations relate to individual and collective behavior, rather than treating learning exclusively as numerical weight optimization.

OpenEvolve is the motivating program-evolution paradigm. The current implementation is a supporting research workbench with historical program inspection, fixed-model experiments and independent mathematical evidence; it does not establish the intended multi-agent structural-learning capability. Generated-code execution remains on HOLD.

**Governing design decision:** [ADR-016: agent-centered structural learning](docs/STRUCTURAL_LEARNING_DESIGN.md). Design review is the next milestone. U6–U9 and unrelated feature work are deferred; no new implementation is authorized by the design decision.

## Start here

- [Research documentation (standalone interactive HTML)](docs/research.html) — research vision, mathematical foundations, system architecture, recorded experiments and acceptance.
- [Research vision](docs/RESEARCH_VISION.md) — purpose, scope and scientific distinctions.
- [Research roadmap](docs/RESEARCH_ROADMAP.md) — proposed Increment 14 and subsequent decisions.
- [Increment 13 delivery](docs/increment_13_delivery.md) and [acceptance matrix](docs/increment_13_acceptance_matrix.md).
- [Architecture audit](docs/increment_13_architecture_audit.md), [scientific review](docs/increment_13_scientific_review.md), [performance measurements](docs/increment_13_performance.md).

GitHub displays HTML as source; download the HTML file and open it in a browser to use its interactive charts and navigation. The file is self-contained. No Pages deployment is implied.

## Current status

**Latest software baseline:** U5 revision [1d9b911](https://github.com/paulsimvient/EvolvoLLMModel/commit/1d9b911ec79c56f42f718abededef42f27a0d1f0), [CI 47675579474](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47675579474), all three jobs passed (112 scientific tests, 25 browser tests). This is not acceptance of multi-agent structural learning. The table below retains the historical Increment 13 acceptance.

**Accept with specific limitations for the documented synthetic research scope** (Increment 13). This is not empirical human-behavior validation, physical oceanographic validation, or authorization to execute generated source.

| Verified baseline | Result |
|---|---|
| Tested revision | [6ee3850b1121a00592e8c09999eaade0b32eafba](https://github.com/paulsimvient/EvolvoLLMModel/commit/6ee3850b1121a00592e8c09999eaade0b32eafba) |
| Acceptance documentation revision | d96536f625e2c7fc01135f0307811e2d168c1d7c |
| CI | [47650453785](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47650453785), all three jobs passed |
| Scientific / integrity unit tests | 96 passed |
| Live Chromium tests | 13 passed |
| Fixed collective validation | 192/192 trials; 29,952 agent states; 160,608 numerical checks |
| Maximum discrepancy against scalar reference | 2.842170943040401e-14 |
| Decreased disagreement with increased group error | 69 recorded cases |
| Generated-code execution | HOLD |

The numerical reference shares Python RNG semantics with production. Recorded content hashes establish integrity, not authenticity or scientific truth. CI verifies software behavior within its tested scope, not model realism.

## Unified discovery research branch

This branch contains an unaccepted standalone computational discovery slice. [Scope, method and acceptance criteria](docs/design/UNIFIED_DISCOVERY_SLICE.md). The default Studio workspace is Program discovery: both bounded native OpenEvolve benchmarks use one run/candidate/observation context, with the sorting-network benchmark primary and scalar regression as a positive control. General discovery, arbitrary generated Python and generated policy execution remain HOLD. No agent-control capability or evolutionary improvement is established until actual evidence is reviewed.

## Studio workspaces

The earlier U5 baseline opened the fixed mathematical representation experiment in a common shell. The Program archive presents historical ancestry, source differences and static evidence. These are supporting views; neither is the intended agent-centered learning system. See [governing design](docs/STRUCTURAL_LEARNING_DESIGN.md).

| Workspace | Purpose |
|---|---|
| Agents | Abstract scalar collective estimation; fixed computational models and matched-condition comparisons |
| World | Independent passive synthetic environmental benchmark |
| Evolution | Observed SciPy numerical search populations and recorded measurements |
| Program lineage | Read-only historical OpenEvolve records; archived source stays inert |
| Analysis | Numerical comparison, sealed mathematical campaigns, recorded collective validation evidence |

These workspaces have separate experimental semantics and clocks. An entity, its state, a mathematical model, a program artifact and scientific evidence are distinct objects. No evolved or generated program controls geographic entities or operational systems.

## Supported startup

```bash
./scripts/start.sh
# http://127.0.0.1:8765/
```

To explicitly reproduce the fixed abstract collective-estimation protocol and generate a local sealed report:

```bash
PYTHONPATH=src python -m evostrategy.studio.collective_validation
```

Then open Analysis → Collective validation evidence. Reading a report does not execute a simulation. An empty archive is explicitly displayed.

## Historical context and boundaries

The original architecture and Phase 0/0.1 research history are preserved. See [frozen design intent](docs/design_intent_phase1.md), [Phase 0.1 closure](docs/phase0_1_closure.md), [runtime integrity specification](docs/phase1a_runtime_integrity_spec.md) and [Studio 0.6 history](docs/studio.md). The historical demonstration stack includes PettingZoo/MPE2, OpenEvolve, OpenSpiel and Colima/Docker; its presence does not establish current execution permission. MAgent2 remains deferred.

The current platform is restricted to abstract, non-operational research. No real-world targeting, weapons, operational planning, autonomous engagement, or evolved entity control. Generated-code execution remains on HOLD; no CoAgentics modifications or integration. The review and main branches are preserved.

## Robotics-relevant sensing feasibility

[Stationary instrument benchmark](docs/robotics_sensing_r0.md) is a bounded offline synthetic measurement experiment in Analysis, not robot control or a robotics runtime. It explores common-mode measurement error without motion, actuation, geographic coupling or generated source.

## Next decision

[Agent-centered target architecture](docs/design/TARGET_ARCHITECTURE.md) — architect's proposed conceptual design and nine decision dispositions, pending owner review. No implementation authorized.

Design acceptance, not another feature increment. Review the agent-centered research objective, terminology, evidence requirements, current architecture gaps and scope in [ADR-016](docs/STRUCTURAL_LEARNING_DESIGN.md). No new evolutionary execution, adaptive policy development, simulation integration or execution privilege is authorized.
