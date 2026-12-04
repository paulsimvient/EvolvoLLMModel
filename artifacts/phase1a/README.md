# Phase 1A evidence

Working vertical slice — not a design document.

## Reproduce

```bash
colima start && docker context use colima
./scripts/phase1a_build_untrusted_image.sh
./scripts/phase1a_vertical_slice.sh
python -m pytest tests/test_trust_boundary.py tests/test_registry_runtime.py -v
```

## Trust boundary

- **Untrusted:** `evostrategy-phase01-untrusted` Docker image — `select_action` only (JSON-line IPC).
- **Trusted:** host process owns MPE2 env, rewards, evidence seals.
- Candidate code is **not** executed in the trusted evaluation process.
- Fail-closed when Docker unavailable.

## Artifacts

| File | Content |
|------|---------|
| `summary.json` | Slice outcome |
| `incumbent_trusted_eval.json` / `generated_trusted_eval.json` | Trust-separated evals |
| `evidence/` | Sealed evaluation records |
| `registry/` | Strategy register / accept / reject / rollback |
| `replay.json` / `replay_full.json` | Deterministic replay |
| `trajectory.html` | Visualization of **actual** recorded trajectory |
