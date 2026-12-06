# Increment 14 — Design: unified computational learning laboratory

**Baseline tip at plan approval:** `d96536f` (branch tip may include later OPS fixes).  
**ADR:** ADR-015.

## Unifying question

How does changing the structure of a computational program change its ability to understand and solve a problem?

## Layers

| Layer | Responsibility |
|-------|----------------|
| Experiment definition | Problem, protocol, assumptions, applicable evidence |
| Data | Immutable observations |
| Computational representation | Versioned structures / formulas / historical source |
| Evaluation | Recorded comparable measurements |
| Evidence | Independent verification, provenance, integrity |
| Presentation | World, engineering inspector, evidence panels |

## Primary protocol: representation structure (`representation_structure_v1`)

- Truth: \(y = x^2\) (synthetic, known).
- Training \(x \in \{-2,-1,0,1,2\}\); held-out \(x \in \{-1.5,-0.5,0.5,1.5\}\).
- Representation A: \(a + bx\) (2 adjustable parameters).
- Representation B: \(a + b x^2\) (2 adjustable parameters).
- Fit: ordinary least squares.
- Metrics: training RMSE, held-out RMSE, coefficients, residuals, wall time.
- Independent verification: stdlib recomputation of fits and RMSEs (distinct from NumPy production path).
- **Establishes:** under matched parameter count, computational structure can change error.
- **Does not establish:** that evolution discovered B; robot control; geographic coupling.

## UI mapping

| Perspective | Role |
|-------------|------|
| Experiment World | Problem visualization for the active protocol |
| Computational Engineering | Formulas / source / parameters / structural history |
| Experimental Evidence | Accuracy, generalization, verification, provenance |

Protocol picker (secondary): Representation · Collective · Geographic · SciPy search · Lineage archive · Sensing (documented).

## Non-claims

- No autonomous robot learning.
- No claim that OpenEvolve discovered the better representation.
- No geographic learning loop.
- Generated-code HOLD remains closed; archived programs remain inert text.
- Content hash ≠ authenticity ≠ empirical validity (Increment 13).
