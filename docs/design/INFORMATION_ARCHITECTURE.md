# Information architecture (conceptual)

**Status:** Conceptual UX only — **no frontend implementation authorized** by this document.  
**Governance:** ADR-016 §5.  
**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`.

## 1. Primary user questions

A future interface should answer, in order:

1. **Which agents** (or agent roles) are in this experiment, and what is each one’s state?  
2. **Which computational representation / policy / program** are they using?  
3. **Did that representation’s structure change**, and how (diff / AST / missing parent)?  
4. **What individual and collective outcomes** were recorded under which conditions?  
5. **What evidence** supports or withholds a learning claim?

Dashboards that only list disconnected labs fail this order.

## 2. Conceptual views (not a new design system)

| View | User inspects | Supporting data | Currently available? |
|------|---------------|-----------------|----------------------|
| Agent roster & state | Identities, memory/beliefs, last obs/action | Runtime episode records; collective frames | Partial (collective live; MPE2 trusted offline) |
| Representation / policy | Formula, source, model id, parameter count | Representation fits; lineage source; registry | Partial (no unified agent↔program binder) |
| Structural change | Diff vs parent/baseline; classification | `structural_diff`, lineage | Yes (historical OE) |
| Behavioral outcomes | Individual & group metrics by condition | Collective validation; MPE2 rewards; recorded OE scores | Partial / incomparable across protocols |
| Evidence dossier | Hash, verify status, provenance, failures, limitations | Evidence services; 14B/14C | Yes per protocol; not cross-coupled |
| Environment context | Protocol assumptions, synthetic labels | Experiment manifests | Yes, fragmented |

## 3. Relationship availability matrix

| From \ To | Agent | Program | Evaluation | Geo observation | Sensing report |
|-----------|-------|---------|------------|-----------------|----------------|
| Agent (collective) | — | unavailable (fixed rules) | via trial metrics | unavailable | unavailable |
| Agent (MPE2 trusted) | — | strategy SHA (fixture) | episode record | unavailable | unavailable |
| Program (OE archive) | unavailable | lineage edges | recorded eval / scalar check | **unavailable** | **unavailable** |
| Representation OLS | N/A | formula ids A/B | sealed RMSE verify | unavailable | unavailable |

Missing cells must remain **explicitly unavailable** in any future UI. Do not fabricate trajectories linking OE programs to maps or instruments.

## 4. Evaluation of existing surfaces

| Existing surface | Supports primary questions? | Notes |
|------------------|----------------------------|-------|
| Lineage / structural IDE | Q2–Q5 for historical programs | Closest primary; HOLD; robot mesh illustrative |
| Collective Agents | Q1 + fixed-model state change | Not learned policies |
| Representation workbench | Q2 positive control (structure vs params) | Not agents |
| Evolution SciPy | Parameter-change dynamics | Not source evolution |
| Geographic World | Environment support | Passive; no policy coupling |
| Sensing | Information-quality support | Offline synthetic |
| U3–U5 shell | Navigation / inspection infra | Reuse; do not redefine product |

## 5. Presentation vs observation

| Kind | Examples | Rule |
|------|----------|------|
| Experimental observation | Particle positions, beliefs, training points, sealed readings | Bind to identity + protocol |
| Illustrative geometry | Robot lab mesh, schematic landmask, decorative viewport | Label as non-observational; never as evidence of learning |

## 6. Target information flow (conceptual)

```text
Experiment definition
        │
        ├─► Environment assumptions
        ├─► Agent identities & states
        ├─► Representation / policy / program artifact
        ├─► Evaluation records (individual + collective)
        └─► Evidence dossier (integrity, verification, limitations, unavailable links)
```

One experiment context may host multiple perspectives; perspectives must not invent cross-experiment couplings.

## 7. Non-goals for UX

- Another dashboard of unrelated demos.  
- Decorative robot laboratory as the product definition.  
- Implied live learning curves without records.  
- Synchronizing incompatible clocks for visual effect.
