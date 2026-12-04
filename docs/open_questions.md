# Open Questions — Phase 0 (disposition)

## Resolved by architectural approval (2026-12-04)

| # | Question | Disposition |
|---|----------|-------------|
| 1 | OpenEvolve vs bake-off | **OpenEvolve provisional**; no Phase 0b bake-off required to proceed |
| 4 / 10 | MiniGrid / OpenSpiel-first demo | **Superseded:** MPE2 `simple_tag` primary demonstrator; OpenSpiel = verification; MiniGrid low priority |
| 11 | L2 vs L3 first | **Phase 1:** L1 runtime + bounded L2 on `simple_tag`; L3 offline later |
| 12 | Reimplement WOP/PM | **Defer;** use OpenSpiel CFR+/DCFR/PSRO baselines when L3 starts |
| 13 | CSRO | **Technical reference only** — not a dependency |
| 15 | `simple_tag` vs custom ParallelEnv | **Approved: `simple_tag` first; no custom ParallelEnv initially** |
| 16 | MAgent2 in Phase 1? | **Phase 2 / scale track only** (not Phase 1 stretch required) |
| 17 | Collective metrics for Phase 1 | **Minimum set:** (a) episode team/role return sums, (b) capture/contact count if exposed by env infos/rewards, (c) policy-version entropy / role-wise policy diversity count. Refine after first real eval harness. |
| 18 | Schema format | **JSON Schema + JSON artifacts now;** protobuf later only if CoAgentics requires |

## Still open (do not block Phase 0 closure; decide early Phase 1)

| # | Question | Default if unset at Phase 1 start |
|---|----------|-----------------------------------|
| 2 | LLM for Phase 1 evolve demos | Local Ollama coder model; document model id in experiment config |
| 3 | Docker / isolation required day one? | **Fail closed:** untrusted generated Python requires hardened container isolation. Ordinary subprocess fallback is **forbidden**. Trusted fixtures only may run outside isolation when explicitly labeled. |
| 5 | Acceptance threshold rule | Retain incumbent unless candidate beats baseline on sealed seeds by configured margin (exact margin set in Phase 1 config before runs) |
| 6 | Numerical param tuning | Phase 3 |
| 7 | LEAR license | Reimplement ideas only; do not copy LEAR source |
| 8 | OpenEvolve pin | **PyPI `openevolve==0.4.1`** (also record upstream SHA `3c51b47…` in vendor notes) |
| 9 | Python version | **3.12.x** (`requires-python >=3.12,<3.13`) |
| 14 | Distillation human review | Required checklist sign-off in acceptance artifact before registry promote |

## Explicitly not reopening

Broad technology surveys; Melting Pot; new evolutionary engines; CoAgentics code integration; custom combat sims.
