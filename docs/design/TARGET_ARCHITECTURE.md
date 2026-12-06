# EvoStrategy — Agent-centered target architecture

**Design authority:** architecture proposal prepared for Paul Cummings, 2026-12-06.
**Status:** Proposed for owner acceptance; design only.
**Source baseline:** cccded7de70ecf55e5a1e943726567d5f166d2f8.
**Governing restriction:** [ADR-016](../STRUCTURAL_LEARNING_DESIGN.md). Existing execution HOLD, noncombat and non-operational scope remain authoritative.
**Review basis:** [foundational review](FOUNDATIONAL_ARCHITECTURE_REVIEW.md), [domain model](CONCEPTUAL_DOMAIN_MODEL.md), [decision register](ARCHITECTURAL_DECISION_REGISTER.md), [claims](SCIENTIFIC_CLAIMS_AND_EVIDENCE.md), [information architecture](INFORMATION_ARCHITECTURE.md). CI [47679487006](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47679487006) succeeded at the reviewed revision. This is not scientific acceptance.

## 1. Product definition

The intended research subject is an agent with a code-based computational representation in a multi-agent system. The motivating hypothesis is that structural differences in code, rather than exclusively numerical weight differences, can correspond to differences in individual and collective computational capability. OpenEvolve is the motivating technology for program evolution. It is not the agent, its model, the environment, or a proof of learning.

This is not a proposal for another numerical laboratory or evidence dashboard. It is also not an accepted design for an operational adaptive policy engine. The owner's envisioned applications include robotics, drones and wargames. The architecture here deliberately addresses conceptual distinctions and the supported research/inspection domain, not design of an evolving combat or drone-control system. A complete architecture for those applications is not delivered. Do not silently reinterpret a supporting benchmark as achievement of that vision.

**Product test:** Can a researcher understand what an agent's representation is, how it differs from another representation, what actual observations exist, and which individual and collective claims are supported? If the data do not establish a relationship, the answer must be unavailable rather than fabricated.

## 2. Decisions about the computational model

An agent is an individual instance; a computational model is an abstract representation of a relationship or process. A policy is the special case concerned with behavior. A program artifact is a particular recorded implementation. These are separate objects.

A model can have several recorded implementations. Several agents can reference the same model while holding different states. The relation between an agent and a program must be established by actual evidence; a shared name or display position does not establish a binding. Source hashes identify bytes, not semantic equivalence or individual identity.

The distinction between state, parameters and structure is essential:

| Change | What can be established | What does not follow |
|---|---|---|
| State | Different recorded internal information | A different program |
| Parameter | Different numerical values within a declared structure | A different algorithm |
| Text | Different source bytes | Different computation |
| Syntax | Different parsed structure | Different semantics |
| Computation | A justified difference in represented transformation | Improved capability |
| Outcome | A measured difference in recorded conditions | Causal attribution or learning |

Two different source texts may implement the same mathematical transformation. Two identical programs can produce different outcomes with different information. A complexity count is neither a measure of intelligence nor semantic equivalence. A numerical literal change may be semantically important while remaining a parameter-only change in the declared representation. Record ambiguity instead of guessing.

## 3. Target logical organization

The proposed organization is a small set of responsibilities, not a new collection of services or packages. It is intentionally an information and research architecture, not an executable policy-evolution pipeline.

```text
                        RESEARCH QUESTION
                               |
                 recorded experiment context
                               |
        +----------------------+----------------------+
        |                      |                      |
    Agent record          Representation         Outcome record
    identity, state        model, source           individual/group
        |                      |                      |
        +------------ supported relationships -------+
                               |
                   Evidence and claim assessment
                               |
                      Research workbench
```

The edges denote inspectable relationships, not operational control or feedback paths. Only recorded or independently established relationships may be instantiated. The current repository does not establish a link joining evolved programs to active agents. Preserve this gap explicitly.

### Responsibilities and ownership

| Responsibility | Authoritative information | Existing component to retain |
|---|---|---|
| Experimental context | Protocol and actual observation scope | Existing protocol records |
| Agent information | Recorded identity and internal-state observations | Fixed collective reference; isolated historical records |
| Computational representations | Source bytes, recorded model identity, structural differences | Lineage inventory, structural diff |
| Historical change | Native run, candidate identity, parent and attempts where recorded | Historical attempts and snapshot-bound archive |
| Scientific evidence | Recorded evaluation, checks, limitations and provenance | Evidence integrity and historical math evidence |
| Presentation | Selection and viewing state only | Existing workbench shell and inspectors |

No duplicate registry, database, event broker, model provider, simulation engine or job scheduler is justified. Do not infer that the historical strategy registry is connected to the current program archive. Do not connect the isolated runtime to Studio. The execution restriction is not a layer of this information architecture to be circumvented.

## 4. Conceptual relationships and identity

| Relationship | Cardinality (conceptual) | Current evidence condition |
|---|---|---|
| Experiment contains agent records | Zero or more | Available for fixed collective records; not for standalone OLS or mathematical archive |
| Agent record describes states | Zero or more, experiment-scoped | Available in collective records |
| Agent references model | Zero or more recorded associations | Fixed model identifiers available; do not infer source bindings |
| Model has recorded implementation | Zero or more | Only when source linkage is actually recorded |
| Program has recorded parent | Zero or more documented edges | Run-scoped lineage; missing/conflicting edges explicitly marked |
| Experiment has outcomes | Zero or more records | Protocol-specific, not automatically comparable |
| Claim cites evidence | One or more applicable records | Claims must include limitations and disposition |

These relationships are conceptual, not new runtime contracts. Preserve native identities and hashes. A canonical display reference must distinguish record scope from record content. Agent A01 in two distinct trials is not established to be one persistent individual. The same source bytes in different runs do not establish a common native program identity. Source observations and generation attempts without a candidate must remain distinct.

Relationship status is separate from outcome status: recorded, independently checked, historical assertion, unavailable, conflicting or not applicable. No cross-protocol join based on a matching label, iteration, seed or hash alone.

## 5. Individual and collective evidence

Individual behavior is not equivalent to collective behavior. The existing fixed-rule experiments give a useful mathematical illustration: 69 of 192 recorded trials showed reduced disagreement while group estimation error increased. A group can agree about the wrong quantity. This establishes a result under the specified synthetic assumptions only.

For a recorded set of estimates x_i and reference y, distinguish mean absolute individual error, error of the group mean, and dispersion. The inequality |mean(x_i)-y| <= mean(|x_i-y|) follows from the triangle inequality; dispersion does not determine either error. The same mathematical distinction explains why group-level and individual-level measurements should not be conflated. It does not establish improved coordination or adaptive policy learning.

Different information, initial states and experimental conditions can explain differences in outcomes without any structural change. No causal relationship should be inferred from juxtaposed source differences and unrelated outcome records. A study of representation effects is not evidence of a general-purpose learning system.

## 6. Scientific claim model

Use independent dimensions rather than a single verification ladder in which each green check automatically implies the next.

| Dimension | Question | Current disposition |
|---|---|---|
| Identity | Are the records actually the claimed records? | Supported within documented archive scopes |
| Integrity | Do bytes match the declared content? | Partial; malformed snapshot gap remains |
| Structural evidence | What source/AST difference is observed? | Available for mathematical lineage; semantic equivalence not established |
| Outcome evidence | What evaluation was recorded? | Historical outcomes with failures; provenance incomplete |
| Numerical check | Can an applicable reported quantity be independently recomputed? | Limited scalar/standalone protocol checks |
| Attribution | Is a difference attributable to a representation? | Not established for evolved multi-agent policies |
| Learning | Does evidence establish changed computational capability? | Not established for the central research hypothesis |
| Empirical scope | Does evidence extend to real systems? | Not established |

Treat an unsuccessful evaluation as a recorded failure, not a numerical improvement or a comparable zero score. Repeated checkpoints are not independent evaluations. In the historical standalone mathematical full-rewrite archive, the original successful root and failed descendants do not establish improved capability. The existing OLS positive control shows representation-dependent fit error, not discovery or learning. SciPy numeric search demonstrates numerical search, not code evolution.

## 7. Time and information architecture

Use native history dimensions: recorded state round, observation index, program iteration, evaluator duration, simulation step, and user inspection selection. Never convert them into a universal learning clock. A selected source version must not imply a selected agent state unless the evidence records that association.

The target user experience is organized by research subject and evidence, not by a collection of protocol products:

- First identify the subject and scope of the question.
- Inspect real agent information where it exists.
- Inspect relevant recorded computational representations where a link exists.
- Inspect structural differences, actual outcomes and limitations.
- Keep independent supporting studies available as references, not as proof of the primary research hypothesis.

A source-only historical record must present no agent behavior claim. A fixed-agent study must not imply evolved code. The existing robot scene is an illustrative prop and must not be the product hero or labeled as a live learner. Do not design a new viewport now.

## 8. Architect's decisions on the open register

These are recommended design dispositions, not owner approval to implement.

| ID | Decision | Reason |
|---|---|---|
| ADQ-01 | No additional standalone demonstrator. Keep actual historical mathematical evidence as the existing structural reference, and fixed collective records as the separate agent reference. | No accepted record joins them. The motivating research gap stays explicit. |
| ADQ-02 | Subject-centered inspection is the intended information architecture; do not change landing view until a specific scoped design is accepted. | A default tab cannot solve the research gap. |
| ADQ-03 | HOLD is invariant for this project scope. | Design acceptance does not change execution authority. |
| ADQ-04 | No new engine; historical MPE2 selection is not a target architecture dependency. | Conceptual distinctions are independent of simulation implementation. |
| ADQ-05 | Call existing agents fixed-rule estimators in their actual scope; use accurate source/archive labels. | Avoid implying learned behavior. |
| ADQ-06 | Preserve U3–U5 reusable components; freeze feature migration. | Supporting engineering is not the core product. |
| ADQ-07 | Keep registry and lineage separate. | Native identity and permissions differ. |
| ADQ-08 | Remove misleading dead discovery presentation only in an explicitly approved maintenance change; retain denial tests. | No new capability is gained by keeping dead controls. |
| ADQ-09 | Recommend highest-priority narrow correction of incorrect HOLD reporting. | Health status must reflect actual restrictions. No permission changes. |

Source recheck at cccded7 confirms DRIFT-14: env_status reports allowed_independent while the launch entry is held. It confirms DRIFT-17's eager legacy loop startup by inspecting app lifespan. DRIFT-18 is qualified: App directly mounts a single SensingWorkspace for the sensing protocol; both older helper branches remain, and Analysis has an independent instance. The older branches' presence is not proof of simultaneous double mounting. Treat as redundant presentation paths pending reachability/lifecycle evidence.

## 9. Scope for future Cursor assignments

Cursor implements a specific accepted engineering task; Cursor does not redefine the product. The architect owns the conceptual architecture, scope, component responsibilities and acceptance tests. The owner approves the design and implementation scope. Each delivery returns to the architect for source and evidence review.

The immediate optional maintenance assignment, if explicitly authorized, is DRIFT-14 only: report HOLD accurately in the existing health metadata, test the response and preserve the existing denial behavior. This is a correctness issue, not progress on autonomous structural learning. Do not bundle UI migration, new experiments, runtime activation or execution changes into it.

For the supported research architecture, further work must identify a real available evidence relationship and a concrete scientific question before proposing code. Do not propose a universal runtime interface, candidate evaluation integration, policy optimization, control adapters or links to military or drone simulations. Do not automatically initiate a new round of historical inventory, visualization or demonstrations.

## 10. Acceptance and unresolved boundary

**Architect recommendation:** accept this conceptual research/information architecture with specific limitations, subject to owner's review. Withhold implementation acceptance. The full envisioned executable multi-agent policy learning system is not designed or delivered here; its military/drone optimization applications are outside supported scope.

- No generated-code or archived-code execution authorized.
- No adaptive agent controller or program-optimization mechanism designed.
- No new simulation, program artifact, metric or experimental result.
- No implementation changes or protected-branch changes.
- U6–U9 remain deferred.
- Do not claim progress toward the central executable learning capability merely because documents or a narrow correctness fix are accepted.

**Stop condition:** owner reviews the decisions above. Do not automatically commission another design inventory or start implementation.
