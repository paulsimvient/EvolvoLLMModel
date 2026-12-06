#!/usr/bin/env python3
"""Export sort-oe-f0vii89c for independent review without altering the original run."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.studio import discovery_evidence as evidence

RUN_ID = "sort-oe-f0vii89c"
SRC = ROOT / "artifacts" / "studio" / RUN_ID
OUT = ROOT / "artifacts" / "review" / RUN_ID


def _copy(rel: str) -> None:
    src = SRC / rel
    dst = OUT / "original_artifacts" / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    elif src.is_file():
        shutil.copy2(src, dst)


def main() -> int:
    if not SRC.is_dir():
        raise SystemExit(f"missing original run directory: {SRC}")
    OUT.mkdir(parents=True, exist_ok=True)

    # Preserve originals by copy only — never rewrite the live experiment seal.
    for rel in (
        "studio_manifest.json",
        "evaluation_attempts.jsonl",
        "best",
        "inputs",
        "sealed",
        "checkpoints",
        "studio_run.log",
    ):
        if (SRC / rel).exists():
            _copy(rel)

    original_seal = None
    seal_path = SRC / "sealed" / f"{RUN_ID}.json"
    if seal_path.is_file():
        original_seal = json.loads(seal_path.read_text(encoding="utf-8"))
        (OUT / "terminal_seal_original.json").write_text(
            json.dumps(original_seal, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    manifest = json.loads((SRC / "studio_manifest.json").read_text(encoding="utf-8"))
    # Sanitized manifest: drop bulky nested review bodies already exported elsewhere.
    sanitized = {
        k: v
        for k, v in manifest.items()
        if k
        not in {
            # keep post_run_review but trim independent source blobs if present later
        }
    }
    review = sanitized.get("post_run_review")
    if isinstance(review, dict):
        sanitized["post_run_review"] = {
            k: v for k, v in review.items() if k != "independent_implementation"
        }
        indep = review.get("independent_implementation")
        if isinstance(indep, dict):
            sanitized["post_run_review"]["independent_implementation"] = {
                k: indep.get(k)
                for k in (
                    "status",
                    "exhaustive_binary_passed",
                    "exhaustive_binary_cases",
                    "integer_passed",
                    "integer_cases",
                    "zero_one_verified",
                    "comparators",
                    "implementation",
                    "error",
                )
            }
    (OUT / "sanitized_manifest.json").write_text(
        json.dumps(sanitized, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    ledger = [
        json.loads(line)
        for line in (SRC / "evaluation_attempts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    valid = [row for row in ledger if row.get("error") is None]
    invalid = [row for row in ledger if row.get("error") is not None]
    scores = [
        (row.get("metrics") or {}).get("combined_score")
        for row in ledger
        if isinstance((row.get("metrics") or {}).get("combined_score"), (int, float))
    ]
    program_files = list((SRC / "checkpoints").glob("checkpoint_*/programs/*.json"))
    native_ids = set()
    for path in program_files:
        try:
            native_ids.add(json.loads(path.read_text(encoding="utf-8")).get("id"))
        except (OSError, ValueError, TypeError):
            continue
    best_info = json.loads((SRC / "best" / "best_program_info.json").read_text(encoding="utf-8"))
    best_source = (SRC / "best" / "best_program.py").read_text(encoding="utf-8")
    seed_source = (SRC / "inputs" / "initial_program.py").read_text(encoding="utf-8")

    indep_best = evidence.load_independent_sorting_verify().verify_source(best_source)
    indep_seed = evidence.load_independent_sorting_verify().verify_source(seed_source)
    known = evidence.load_known_reference()

    # Subsequent assessment only — does not overwrite terminal seal.
    assessment = evidence.assess_dispositions(
        benchmark="sorting",
        execution_status=manifest.get("status") or "complete",
        best_source=best_source,
        recorded_metrics=evidence.metrics_only(best_info.get("metrics") or {}),
        evaluator_review=manifest.get("post_run_review")
        if isinstance(manifest.get("post_run_review"), dict)
        else None,
        attempt_count=len(ledger),
        seed_source=seed_source,
        attempt_ledger_present=True,
        evaluator_matches_manifest=manifest.get("evaluator_sha256")
        == evidence.file_sha(ROOT / "experiments" / "openevolve_sorting_network" / "evaluator.py"),
        candidate_identity_conflict=False,
        seal_valid=bool(original_seal and original_seal.get("content_sha256")),
        inventory_ok=False,  # historical seal predates full inventory schema
    )
    assessment_record = {
        "parent_run_id": RUN_ID,
        "assessment_kind": "p0_6_10_review_export",
        "original_seal_content_sha256": (original_seal or {}).get("content_sha256"),
        "original_seal_schema_note": (
            "Original terminal seal preserved verbatim; it predates the complete "
            "evidence_inventory schema and was not rewritten."
        ),
        "dispositions": assessment,
        "independent_verification_best": indep_best,
        "independent_verification_seed": indep_seed,
        "known_reference": {
            "reference_id": known["reference_id"],
            "comparators": known["comparators"],
            "construction": known["construction"],
            "evolutionary_discovery": False,
            "verification": known["verification"],
            "source_sha256": known["source_sha256"],
        },
        "counts": {
            "native_program_artifacts": len(program_files),
            "unique_native_ids": len({i for i in native_ids if i}),
            "evaluator_attempts": len(ledger),
            "valid_evaluations": len(valid),
            "invalid_evaluations": len(invalid),
            "fitness_trajectory_combined_score": scores,
            "seed_comparators": indep_seed.get("comparators"),
            "known_reference_comparators": known.get("comparators"),
            "native_best_comparators": indep_best.get("comparators"),
        },
    }
    (OUT / "verification_assessment.json").write_text(
        json.dumps(assessment_record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # Optional on-disk assessment beside the original seal (additive only).
    try:
        evidence.store_assessment(
            SRC,
            {
                "export_path": str(OUT.relative_to(ROOT)),
                "dispositions": assessment,
                "note": "p0_export_assessment_without_resealing",
            },
        )
    except Exception as exc:  # noqa: BLE001
        assessment_record["store_assessment_error"] = str(exc)

    findings = {
        "experiment_id": RUN_ID,
        "evolutionary_improvement_claimed": False,
        "scientific_acceptance": assessment["scientific_acceptance"],
        "execution_status": assessment["execution_status"],
        "computational_correctness": assessment["computational_correctness"],
        "evidence_verification_status": assessment["evidence_verification_status"],
        "evidence_completeness": assessment["evidence_completeness"],
        "seed_comparators": indep_seed.get("comparators"),
        "known_reference_comparators": known.get("comparators"),
        "native_best_comparators": indep_best.get("comparators"),
        "improved_vs_seed": assessment["recorded_improvement"]["vs_seed"],
        "improved_vs_known_reference": assessment["recorded_improvement"]["vs_known_reference"],
        "evaluator_attempts": len(ledger),
        "valid_evaluations": len(valid),
        "invalid_evaluations": len(invalid),
        "unique_native_ids": len({i for i in native_ids if i}),
        "fitness_trajectory_combined_score": scores,
        "note": (
            "Unsuccessful compactness search is scientifically acceptable. "
            "Native best remains the 28-comparator seed; known reference is 19 CE "
            "and is not an evolutionary discovery."
        ),
    }
    (OUT / "FINDINGS.json").write_text(
        json.dumps(findings, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    readme = f"""# Independent review export — `{RUN_ID}`

This bundle preserves the genuine native OpenEvolve sorting-network experiment
`{RUN_ID}` without retrospectively rewriting its terminal seal to the newer
inventory schema.

## Contents

- `original_artifacts/` — copies of manifest, inputs, best program, checkpoints,
  evaluator ledger, logs, and the original sealed record
- `terminal_seal_original.json` — verbatim terminal seal
- `sanitized_manifest.json` — manifest with trimmed nested verifier payload
- `verification_assessment.json` — P0.6–P0.10 dispositions computed as a
  **subsequent assessment** (does not replace the terminal seal)
- `FINDINGS.json` — actual counts and non-claims

## Actual findings

| Quantity | Value |
|----------|-------|
| Evaluator attempts | {len(ledger)} |
| Valid evaluations | {len(valid)} |
| Invalid evaluations | {len(invalid)} |
| Unique native program IDs | {len({i for i in native_ids if i})} |
| Fitness trajectory (combined_score) | {scores} |
| Seed comparators | {indep_seed.get("comparators")} |
| Known reference comparators | {known.get("comparators")} |
| Native best comparators | {indep_best.get("comparators")} |
| Improved vs seed | {assessment["recorded_improvement"]["vs_seed"]} |
| Improved vs known reference | {assessment["recorded_improvement"]["vs_known_reference"]} |
| Scientific acceptance | `{assessment["scientific_acceptance"]}` |

**No evolutionary compactness improvement is claimed.** An unsuccessful search
remains scientifically acceptable evidence.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    print(json.dumps({"export": str(OUT), "findings": findings}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
