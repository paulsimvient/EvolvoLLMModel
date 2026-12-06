"""Known 19-comparator eight-wire sorting network (Batcher odd-even mergesort).

This module publishes a literature construction used as a compactness reference.
It is NOT an evolutionary discovery and must not be presented as one.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

# Batcher odd-even mergesort for n=8; size 19, depth 6 (Knuth / TAOCP cited minimum).
# Independently machine-checked in multiple public verifiers; we re-verify exhaustively.
REFERENCE_ID = "batcher_oddeven_n8_s19_v1"
REFERENCE_COMPARATORS = (
    (0, 1), (2, 3), (4, 5), (6, 7),
    (0, 2), (1, 3), (4, 6), (5, 7),
    (1, 2), (5, 6),
    (0, 4), (1, 5), (2, 6), (3, 7),
    (2, 4), (3, 5),
    (1, 2), (3, 4), (5, 6),
)
REFERENCE_CONSTRUCTION = "literature_batcher_odd_even_mergesort"
REFERENCE_EVOLUTIONARY_DISCOVERY = False

_REFERENCE_SOURCE = (
    "# Known reference — Batcher odd-even mergesort (n=8, size 19).\n"
    "# Not produced by OpenEvolve; not an evolutionary discovery.\n"
    "def sort_network():\n"
    "    return [\n"
    + "".join(f"        ({a}, {b}),\n" for a, b in REFERENCE_COMPARATORS)
    + "    ]\n"
)


def reference_source() -> str:
    return _REFERENCE_SOURCE


def reference_metadata() -> dict:
    return {
        "reference_id": REFERENCE_ID,
        "comparators": len(REFERENCE_COMPARATORS),
        "pairs": [list(p) for p in REFERENCE_COMPARATORS],
        "construction": REFERENCE_CONSTRUCTION,
        "evolutionary_discovery": REFERENCE_EVOLUTIONARY_DISCOVERY,
        "source": reference_source(),
    }


def verify_reference() -> dict:
    """Exhaustive verification via the independent verifier (separate from fitness)."""
    path = Path(__file__).resolve().parent / "independent_verify.py"
    spec = importlib.util.spec_from_file_location("sorting_reference_independent", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("independent verifier unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    result = mod.verify_source(reference_source())
    result["reference_id"] = REFERENCE_ID
    result["construction"] = REFERENCE_CONSTRUCTION
    result["evolutionary_discovery"] = REFERENCE_EVOLUTIONARY_DISCOVERY
    return result
