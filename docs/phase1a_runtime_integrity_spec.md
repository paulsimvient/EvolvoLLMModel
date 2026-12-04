# Phase 1A — Defensive Runtime and Evidence Integrity Specification

Version: 1.0 | Status: proposed, not accepted
Baseline: fe69cd765333e1d1a1f2a324cea0b0fa59f0a246
Scope: software security, record integrity, and reproducibility with inert, benign fixtures only.
This specification supplements v1.2; it does not authorize new adaptive behavior, deployment, operational military scenarios, swarm optimization, or CoAgentics integration.

## 1. Purpose and non-goals
Establish an auditable stop state in which existing experimental artifacts can be inspected without running generated programs. Close the gap between the documented restrictions and executable behavior. Establish acceptance criteria for defensive software integrity independently of experimental performance. Do not modify objectives, policies, observations, action spaces, learning algorithms, environments, or simulation fidelity.

## 2. Baseline findings
| ID | Defect | Current disposition |
|---|---|---|
| R01 | Blocking worker reads; deadlines declared but not enforced | Open; generated execution disabled |
| R02 | Documentation prohibits generated evaluation while demo invokes it | Immediate stop gate required |
| R03 | Caller-provided fixture trust flag | Not an authorization credential |
| R04 | Registry acceptance not bound to independent evidence | Open; no generated promotion |
| R05 | Default rollback history ambiguity | Fixture-only review required |
| R06 | Unbounded IPC and memory responses | Open; generated execution disabled |
| R07 | Orphaned source after interrupted registration | Open; reject rather than overwrite |
| R08 | Single-writer registry | Explicit limitation |
| R09 | Different evaluation and replay semantics | Do not claim equivalence |
| R10 | No independent test execution or CI evidence | Open |

## 3. Authority and trust boundaries
Treat all generated source, worker messages, experimental output, prompts, and archived artifacts as data of unverified origin. An artifact digest establishes content identity, not safety, authorship or authorization. A behavioral result must not change execution privileges. Registry metadata alone cannot establish trust. Host execution is limited to explicitly reviewed, exact-identity fixtures; the presence of an accepted status is insufficient. Separate source provenance, execution permission, and evidence disposition in every administrative record.

## 4. Review-stage execution state
The review branch is closed to untrusted execution. The prohibition applies before container creation, source execution, or experiment initialization. Docker availability is not permission to execute. No environment-variable override, ordinary subprocess fallback, or alternate evaluator may reopen this gate. Historical artifacts remain readable. Explicitly reviewed fixture-only tests may run without generated code. Test reports must label the scope accurately. Reopening any execution gate is a separate human decision, not a consequence of a test or favorable score.

State model:
- HOLD: inspect existing files, run inert software tests, reject generated execution.
- REVIEW: examine source identity, provenance, and recorded control evidence; no generated execution.
- CLOSED: an administrative finding has been resolved and independently verified; does not authorize generated execution.
No transition in this specification enables generated execution.

## 5. Defensive resource-control acceptance criteria
Before any separate review of a general-purpose isolated execution service, demonstrate bounded lifetime, bounded input/output and memory consumption, deterministic failure classification, cleanup after interruption, and absence of host file or credential exposure. Verification must use independent inert fixtures, not adaptive agents. A missing control, skipped test, unknown runtime identity, or interrupted run is not PASS. This specification does not prescribe or authorize a new generated-code execution service.

## 6. Administrative registry integrity
The registry is a single-writer local store. Content identifiers must correspond to actual bytes. A duplicate registration must preserve the original record, status, and lineage. Unknown parents and rejected rollback targets must not silently succeed. Historical records missing trust metadata remain unverified. Index writes should preserve the last complete record on interruption. Source and index recovery must not overwrite existing evidence; orphaned files are quarantined for human review. Fixture declarations are explicitly scoped administrative assertions, not acceptance evidence. No automatic promotion of generated strategies is authorized.

## 7. Evidence governance
Keep historical evidence immutable. Each review run uses its own directory. A review manifest should identify the reviewed commit, files and SHA-256 values, actual verification method, actual test outcomes, limitations, and reviewer disposition. Distinguish a source inspection, a mocked test, a fixture execution, and an independently witnessed runtime test. Never equate a hash with authentication or a process exit with experiment success. Do not fabricate logs, metrics, results, or timestamps. Mark unavailable evidence unavailable. Do not commit credentials, local private paths, or restricted information.

## 8. Reproducibility
Use repository-relative paths, declared interpreter and dependency identities, and explicit reviewed commit references. Document environmental assumptions. Preserve prior artifacts; do not update historical PASS records to reflect unexecuted tests. Do not claim that a host fixture replay represents an isolated generated-code evaluation. No additional framework is needed for this administrative review.

## 9. Verification matrix
| Gate | Required evidence | Failure disposition |
|---|---|---|
| G01 | Review branch denies untrusted execution before Docker launch | HOLD |
| G02 | Legacy demo cannot start a generated experiment | HOLD |
| G03 | Existing evidence remains readable and unchanged | HOLD |
| G04 | Unreviewed source cannot load in the host | HOLD |
| G05 | Duplicate registration preserves record and status | HOLD |
| G06 | Invalid historical trust/rollback and unknown parents are rejected | HOLD |
| G07 | Source digest mismatch is detected | HOLD |
| G08 | Interruption and concurrent-writer limitations are documented and tested where applicable | HOLD |
| G09 | Report distinguishes actual passes, failures, errors, skips and not-run | HOLD |
| G10 | Independent review of exact commit and scope | HOLD |

A test verifying denial is evidence of the stop gate only, not proof of sandbox effectiveness. Existing historical Docker tests cannot be counted as new passing results. No learning, deployment or operational readiness claim is authorized.

## 10. Delivery and change control
First commit this specification. Second commit the enforceable review-stage stop gate and benign regression tests. Keep main unchanged. Subsequent fixes require individual review against these invariants. Do not merge while independent verification remains outstanding. No new architecture, algorithm development, simulator expansion, or operational integration. Update implementation status and security documentation to reflect actual results only.
