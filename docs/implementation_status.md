# Implementation Status

| Phase | Status |
|-------|--------|
| Phase 0 assessment + amendments v1.0–v1.2 | Accepted archive |
| Phase 0.1 integration feasibility | **Accepted** (independent review) |
| Evaluation integrity trust boundary | **Implemented** (Phase 1A) |
| Phase 1 design intent | Recorded / frozen |
| Phase 1A vertical slice | **Delivered** (`artifacts/phase1a/`) |
| CoAgentics integration | **Deferred / unchanged** |

## Working software (Phase 1A)

- Trust-separated evaluation: untrusted Docker action worker ↔ trusted host MPE2 scorer
- Multi-agent shared-policy runtime with independent memory
- Deterministic replay + trajectory HTML from actual records
- Strategy registry: register / accept / reject / rollback
- Fail-closed isolation gate
- Tests: `tests/test_trust_boundary.py`, `tests/test_registry_runtime.py`

## Review-stage verification

Generated-code experiment launchers are closed. The earlier reproduction instructions and recorded evidence are historical. To inspect the protective restrictions with benign fixtures:

```bash
python -m pytest tests/test_trust_boundary.py tests/test_registry_runtime.py -v
```

The historical Docker-dependent tests are explicitly skipped on this branch. A pass of the remaining tests does not establish sandbox effectiveness or experimental success.

## Runtime integrity review branch

Protective changes restrict host loading to the exact reviewed handcrafted fixture, block automatic promotion of generated registry entries, verify stored source identity and improve single-writer registry durability. These changes are not Phase 1A acceptance. Independent execution, worker deadlines, IPC bounds, evidence identity and CI verification remain outstanding. No new learning, deployment or CoAgentics integration is authorized by this branch. Historical evidence remains historical.

The review branch uses a fresh output directory for every vertical-slice invocation; prior acceptance artifacts are not rewritten. Do not execute the generated-code evaluation path until the outstanding deadline and IPC controls have been independently resolved. The fixture trust designation is a trusted-operator assertion, not an independent acceptance credential; concurrent writers and interruption recovery are not verified.

Specification: [Phase 1A defensive runtime integrity](phase1a_runtime_integrity_spec.md). The current source enforces a generated-code execution hold before Docker probing and closes the two primary experiment launchers. No new test results are claimed by this commit.

## Read-only evidence checker

`scripts/review_manifest.py` checks declared file bytes in a static, trusted review directory. It refuses duplicate and unsafe paths and distinguishes missing, mismatched and non-file records. It does not verify Git identity, authenticate evidence, assess execution or authorize acceptance. It is not designed for a concurrently changing or adversary-controlled directory.

Input format: JSON object with a full `commit` ID and a nonempty `files` array of objects containing repository-relative `path` and lowercase `sha256`. Run `python scripts/review_manifest.py ROOT MANIFEST.json`. Exit zero only denotes matching declared files, not an experiment PASS.

Local verification of the two exact source blobs (Python 3.13.5, isolated temporary directory, standard-library unittest): 10 tests run, 10 passed, 0 failures, 0 errors, 0 skips. Command: `python -m unittest discover -s tests -p test_review_manifest.py -v`. Source blob: cb0367c7f1193654515c5d03189a91117c8824fe. Test blob: 645bf1cf127f884b2539d5cf29197421b7b1a6b7. Python 3.12, full checkout and Docker verification were not run. No changes to execution hold or learning functionality.

## Read-only registry consistency audit

`scripts/review_registry.py` audits a static registry directory without importing or executing stored source. It reports invalid index structures, duplicate JSON keys, source identity and digest discrepancies, nonportable references, missing or unsafe sources, invalid parent/history references, inconsistent active metadata, unregistered source entries and possible interrupted index writes. It never modifies, deletes, quarantines or promotes records. An orphan or temporary index file indicates a potential interruption, not proof of one.

Run `python scripts/review_registry.py REGISTRY_DIRECTORY`. Exit zero denotes only absence of the implemented consistency findings. Authorization, execution verification and recovery remain false. This is not a full history replay or ancestry-cycle check, crash-recovery implementation, concurrency-safe audit, or authenticated evidence verifier.

Local verification: Python 3.13.5, standard-library unittest, isolated inert temporary records; 11 tests run, 11 passed, 0 failures, 0 errors, 0 skips. Command: `python -m unittest discover -s tests -p test_review_registry.py -v`. Tested source blob: 0d4c33fe34c690d1ac176db45bfb8daaa4c1413d. Test blob: daa5f88c252992c77d4e45acdd8171c747850305. Full checkout, Python 3.12, historical registry audit, and Docker were not tested in this round. Generated-code execution remains on HOLD.

## Portable administrative audit CI

The workflow `.github/workflows/review-audits.yml` runs only the two named standard-library read-only audit test suites on Ubuntu with Python 3.12 and 3.13. It triggers on pushes to the review branch and supports manual dispatch where GitHub permits it. Jobs have read-only repository permissions, no persisted checkout credentials, no package installation, no candidate execution, and no simulation or Docker commands. Action references use major-version tags; interpreter patch versions and hosted runner images are not immutable.

Workflow configuration is not evidence of execution. Actual GitHub job conclusions must be reviewed at the exact commit before claiming CI success. The execution hold, independent acceptance gate, and limitations of the read-only audits remain unchanged.

## Recovery assessment and ancestry consistency

The registry audit now reports a manual-review disposition for detected inconsistencies and detects multi-record parent cycles. Its output explicitly denies automatic recovery and preserves original records. No mutation, restoration, execution or activation is implemented. An absence of detected defects is not authorization or proof of recoverability.

Previous CI run 47419213274 for commit ed447f258a8c06afece59c9526d72ac4dccfdc2b completed with GitHub conclusion success. New local verification: Python 3.13.5, 13 registry audit tests passed, zero failures/errors/skips, including the two new tests. Tested source blob eca5b12d8c7a3c56af502b57a084f369d20e6675; test blob 3de2c2d60eaab89aec1d62fdd32f42c7132b9d63. New CI execution results are not yet established. Full runtime, Docker and actual crash recovery remain unverified; generated execution remains on HOLD.
