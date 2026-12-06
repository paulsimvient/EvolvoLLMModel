# EvoStrategy

**Structural computational learning: investigating how changes in the program itself relate to computational capability, rather than learning exclusively through neural-network weight changes.**

The central research object is the computational program and its evidence. Reward-guided program evolution is the motivating paradigm; ordinary numerical optimization and fixed-model simulation are supporting scientific instruments, not substitutes for structural change. The current implementation supports historical program inspection and independent mathematical experimentation; live generated-code execution remains on HOLD.

**Governing design decision:** [Structural computational learning](docs/STRUCTURAL_LEARNING_DESIGN.md). All future increments must be justified against this objective.

## Start here

- [Research documentation (standalone interactive HTML)](docs/research.html) — research vision, mathematical foundations, system architecture, recorded experiments and acceptance.
- [Research vision](docs/RESEARCH_VISION.md) — purpose, scope and scientific distinctions.
- [Research roadmap](docs/RESEARCH_ROADMAP.md) — proposed Increment 14 and subsequent decisions.
- [Increment 13 delivery](docs/increment_13_delivery.md) and [acceptance matrix](docs/increment_13_acceptance_matrix.md).
- [Architecture audit](docs/increment_13_architecture_audit.md), [scientific review](docs/increment_13_scientific_review.md), [performance measurements](docs/increment_13_performance.md).

GitHub displays HTML as source; download the HTML file and open it in a browser to use its interactive charts and navigation. The file is self-contained. No Pages deployment is implied.

## Current status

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

## Studio workspaces

The structural learning laboratory (Program lineage) is the default landing workspace. It presents recorded native ancestry, side-by-side source differences, static syntax outlines and scientific evidence. Other laboratories are secondary and retain independent semantics. The default is the standalone historical mathematical full-rewrite archive; absent evidence is not fabricated. See [interface design](docs/structural_ide_design.md).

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

The next priority is evidence-first analysis of historical OpenEvolve mathematical program structure and recorded evaluation evidence. The earlier fixed-model diversity proposal and further sensing extensions are deferred supporting research. See [the governing design decision](docs/STRUCTURAL_LEARNING_DESIGN.md) and [the versioned research roadmap](docs/RESEARCH_ROADMAP.md). No new evolutionary execution, policy adaptation, simulation engine, primary workspace or execution privilege is authorized.
