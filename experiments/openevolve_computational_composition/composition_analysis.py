"""Novelty, redundancy and experimental equivalence for compositions."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from datasets import development_fixtures  # noqa: E402
from transform_runtime import (  # noqa: E402
    apply_encode,
    parse_transform_source,
    roundtrip,
    simplify_redundant,
    structural_fingerprint,
)


def analyze_pair(source_a: str, source_b: str) -> dict[str, Any]:
    """Distinguish syntactic, structural and behavioral differences."""
    try:
        spec_a = parse_transform_source(source_a)
        spec_b = parse_transform_source(source_b)
    except (ValueError, SyntaxError, TypeError) as exc:
        return {"comparable": False, "error": str(exc)}

    import hashlib

    syn_a = hashlib.sha256(source_a.encode()).hexdigest()
    syn_b = hashlib.sha256(source_b.encode()).hexdigest()
    struct_a = structural_fingerprint(spec_a)
    struct_b = structural_fingerprint(spec_b)
    simp_a = structural_fingerprint(simplify_redundant(spec_a))
    simp_b = structural_fingerprint(simplify_redundant(spec_b))

    encodings_a = []
    encodings_b = []
    behavioral_equal = True
    orig = enc_a_total = enc_b_total = 0
    exact_a = exact_b = True
    for _name, data in development_fixtures():
        orig += len(data)
        try:
            ea, da, oka, _ = roundtrip(spec_a, data)
            eb, db, okb, _ = roundtrip(spec_b, data)
        except (ValueError, TypeError):
            behavioral_equal = False
            exact_a = exact_b = False
            encodings_a.append(None)
            encodings_b.append(None)
            continue
        exact_a = exact_a and oka
        exact_b = exact_b and okb
        enc_a_total += len(ea)
        enc_b_total += len(eb)
        encodings_a.append(hashlib.sha256(ea).hexdigest())
        encodings_b.append(hashlib.sha256(eb).hexdigest())
        if ea != eb:
            behavioral_equal = False

    syntactic_novelty = syn_a != syn_b
    structural_novelty = struct_a != struct_b
    simplified_structural_novelty = simp_a != simp_b
    behavioral_difference = not behavioral_equal

    redundant_rearrangement = (
        syntactic_novelty
        and not simplified_structural_novelty
        and not behavioral_difference
    )
    experimentally_equivalent = (not behavioral_difference) and (
        simp_a == simp_b or struct_a == struct_b
    )
    ratio_a = (orig / enc_a_total) if exact_a and enc_a_total else 0.0
    ratio_b = (orig / enc_b_total) if exact_b and enc_b_total else 0.0
    # Benefit vs baseline B: exact on both sides and strictly better development ratio.
    meaningful_computational_benefit = bool(
        exact_a and exact_b and ratio_a > ratio_b and (
            behavioral_difference or simplified_structural_novelty
        )
    )

    return {
        "comparable": True,
        "syntactic_novelty": syntactic_novelty,
        "structural_novelty": structural_novelty,
        "simplified_structural_novelty": simplified_structural_novelty,
        "behavioral_difference": behavioral_difference,
        "experimentally_equivalent": experimentally_equivalent,
        "redundant_rearrangement": redundant_rearrangement,
        "development_ratio_a": ratio_a,
        "development_ratio_b": ratio_b,
        "meaningful_computational_benefit": meaningful_computational_benefit,
        "meaningful_computational_benefit_candidate": meaningful_computational_benefit,
        "fingerprints": {
            "source_a": syn_a,
            "source_b": syn_b,
            "structural_a": struct_a,
            "structural_b": struct_b,
            "simplified_a": simp_a,
            "simplified_b": simp_b,
        },
        "note": (
            "Meaningful benefit requires exact reconstruction on both sides, a strictly "
            "better development compression ratio, and non-redundant structural or "
            "behavioral change. Syntactic novelty alone is insufficient."
        ),
    }


def analyze_against_references(source: str, references: dict[str, str]) -> dict[str, Any]:
    comparisons = {}
    for name, ref_source in references.items():
        comparisons[name] = analyze_pair(source, ref_source)
    return {
        "references": list(references),
        "comparisons": comparisons,
        "any_redundant_vs_reference": any(
            c.get("redundant_rearrangement") for c in comparisons.values() if c.get("comparable")
        ),
        "any_behavioral_novelty_vs_reference": any(
            c.get("behavioral_difference") for c in comparisons.values() if c.get("comparable")
        ),
    }
