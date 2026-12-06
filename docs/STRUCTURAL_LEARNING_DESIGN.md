# ADR-016 — Agent-centered structural learning: governing design

**Date:** 2026-12-06  
**Decision:** Adopt the clarified research intent; freeze implementation and feature migration pending design review.  
**Scope:** Conceptual architecture and research governance only.  
**Baseline:** `1d9b911ec79c56f42f718abededef42f27a0d1f0`, U5 CI [47675579474](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47675579474), all three jobs passed; 112 scientific tests and 25 browser tests.  
**Precedence:** This decision supersedes the research-priority statements in ADR-015 and the earlier structural-learning decision. It preserves the original historical [Phase 1 design intent](design_intent_phase1.md) as a source of motivation, not as authority to resume blocked execution. Prior evidence and implementation decisions remain historical records.  
**Execution boundary:** HOLD remains. No generated or archived code execution, adaptive entity-control integration, operational/military policy development, drone-control development, or CoAgentics integration is authorized.

## 1. Purpose and non-purpose

EvoStrategy's motivating research question is whether code-based computational policies can undergo structural learning, and how changes in computational representations relate to individual and collective behavior in multi-agent experiments. OpenEvolve is the original motivating program-evolution mechanism, not the agent itself and not a currently active learning runtime. The user intends the broader concept to apply to robotics, drones and games including wargames. Those aspirations are not implementation scope: supported research is bounded, noncombat and non-operational, with no tactical, targeting, pursuit, engagement, robotic or drone controller development.

The product must not be defined by its dashboards, archive, numerical search, sensing demonstrations or graphics. Those are supporting instruments. The existing fixed-regression example is a positive control for representation effects, not structural policy learning. Preserve the distinction rather than substitute that example for the stated goal.

## 2. Conceptual vocabulary

| Concept | Meaning |
|---|---|
| Agent | Distinct computational entity with its own identity and state |
| Model | Computational representation of information or a relationship |
| Policy | Representation of how an agent behaves; a model and a policy are not synonyms |
| Program artifact | Versioned code representing computational logic; source identity is not agent identity |
| Structural change | Change to program logic, distinct from state updates and numerical parameter changes |
| Collective behavior | Observed properties of interacting agents; not reducible to a single agent's outcome |
| Experiment | Specified research problem and its associated observations and evidence |
| Evaluation evidence | Measured or recorded information supporting a bounded claim |
| Learning | A claim about demonstrated changes in capability, not a synonym for source edits |

Multiple agents may share a program representation without sharing identity or state. Different representations need not imply different performance. An LLM proposing a program is not the same thing as a program executing, and neither establishes learning by itself.

## 3. Scientific claims and evidence

The following are research questions, not achieved capabilities or an optimization implementation specification.

- Can structural differences be distinguished from changes in constants or state?
- Can observed differences in computational behavior be attributed to the representation rather than changes in experimental conditions?
- Does evidence support a difference at an individual level, a collective level, or both?
- What do unsuccessful, incomparable or missing results reveal about the limits of the representation?
- Does a bounded observation support a broader claim, or only the exact experiment?

Separate evidence of a source change, a recorded evaluation, an independently checked quantity and a demonstrated learning result. Do not conflate a static diff with behavioral causation, fitness with formal reinforcement learning, agreement with correctness, or software verification with empirical validation. No claim that structural learning outperforms neural learning is established.

## 4. Architectural review of the current baseline

| Existing subsystem | Present role | Governing disposition |
|---|---|---|
| Historical agent runtime and strategy registry | Earlier trusted-fixture connectivity and inert strategy records, subject to HOLD | Preserve historical implementation; do not activate or extend |
| OpenEvolve archive / lineage inventory | Recorded source and ancestry, including unsuccessful generation and evaluation | Retain as historical evidence; no execution or new candidate search |
| Collective fixed-rule estimation | Demonstrates distinct internal states and group measurements under specified rules | Supporting noncombat reference, not learned policies |
| Fixed representation comparison | Matched two-coefficient least-squares positive control | Supporting mathematical reference, not evolved policy |
| Numerical SciPy search | Numeric candidate populations on a standalone objective | Supporting numerical reference, not source evolution |
| Stationary instruments / passive geographic world | Independent synthetic observations | Retain independently; no control or adaptive coupling |
| Evidence services and U3–U5 workbench | Integrity, traceability, read-only inspection and presentation | Reuse where scientifically meaningful; stop further feature expansion |

Current Studio does not provide an accepted end-to-end multi-agent structural-learning system. The historical Phase 0.1 closure reports bounded interoperability; subsequent review restrictions remain unresolved. The two historical standalone mathematical runs do not establish successful structural improvement; failed descendants and missing provenance remain material. The U5 CI verifies tested software behavior, not this motivating research claim.

## 5. Interface intent (conceptual, not implementation)

The user's primary question is what an agent's computational representation means, whether its logic changed, and what the evidence establishes about individual and collective behavior. The UI should answer those questions rather than advertise disconnected demonstrations. A conceptual view may identify agents, relevant recorded program artifacts, observed behavior and the supporting evidence, but only when those relationships actually exist in a supported record. Missing connections must remain explicitly unavailable. Program source and history remain read-only. Independent clocks and incompatible records must not be artificially synchronized.

No new workspace, renderer, simulation, training system or integration is requested by this decision. Do not construct fictional agent trajectories, learned behaviors, policies or performance curves. Retain the reusable workbench as infrastructure rather than redefining the product around it.

## 6. Design-first change control

U6–U9 and earlier feature proposals are deferred. Before accepting any further implementation proposal, review:

1. What precise research question does it address?
2. Is it directly concerned with code-based agent representations or merely supporting infrastructure?
3. What existing component can be reused, and what unnecessary component can be removed?
4. What evidence supports the intended claim, and what remains unknown?
5. Is the proposal within the bounded noncombat research scope and existing execution restrictions?
6. Has the user explicitly agreed to the design before implementation?

If these questions cannot be answered, withhold the change. Do not redirect to a different demonstration without explaining the discrepancy. The next milestone is **design acceptance**, not another numbered implementation. No change to main, review branch, existing artifacts or execution permissions.
