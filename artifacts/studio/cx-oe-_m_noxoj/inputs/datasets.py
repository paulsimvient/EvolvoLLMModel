"""Development and independent assessment corpora for composition research.

Development fixtures may inform search. Assessment fixtures are withheld from
fitness and used only for post-run generalization measurement.
"""
from __future__ import annotations

# --- Development (search / training) ------------------------------------------

DEV_SHORT_RUNS = bytes([0] * 24 + [1] * 24 + [2] * 12)
DEV_MEDIUM_TABLE = (bytes([10] * 10 + [20] * 10 + [30] * 6)) * 4
DEV_MIXED_DELTA = bytes((i + (i % 3)) % 256 for i in range(96))
DEV_NIBBLE_RUNS = bytes([0] * 32 + [7] * 32 + [15] * 16)

DEVELOPMENT: dict[str, bytes] = {
    "dev_short_runs": DEV_SHORT_RUNS,
    "dev_medium_table": DEV_MEDIUM_TABLE,
    "dev_mixed_delta": DEV_MIXED_DELTA,
    "dev_nibble_runs": DEV_NIBBLE_RUNS,
}

# --- Independent assessment (generalization) ----------------------------------

ASSESS_LONG_RUNS = bytes([0] * 120 + [1] * 100 + [3] * 80 + [0] * 60)
ASSESS_STRUCTURED_LONG = (bytes([5] * 16 + [9] * 16 + [12] * 8)) * 10
ASSESS_DELTA_SHIFT = bytes((i * 2) % 256 for i in range(200))
ASSESS_SPARSE = bytes([0] * 50 + [255] + [0] * 50 + [128] + [0] * 80)
ASSESS_NIBBLE_LONG = bytes([i % 16 for i in range(64)] + [4] * 80 + [0] * 40)

ASSESSMENT: dict[str, bytes] = {
    "assess_long_runs": ASSESS_LONG_RUNS,
    "assess_structured_long": ASSESS_STRUCTURED_LONG,
    "assess_delta_shift": ASSESS_DELTA_SHIFT,
    "assess_sparse": ASSESS_SPARSE,
    "assess_nibble_long": ASSESS_NIBBLE_LONG,
}


def development_fixtures() -> list[tuple[str, bytes]]:
    return list(DEVELOPMENT.items())


def assessment_fixtures() -> list[tuple[str, bytes]]:
    return list(ASSESSMENT.items())


def all_named_fixtures() -> dict[str, dict[str, bytes]]:
    return {"development": dict(DEVELOPMENT), "assessment": dict(ASSESSMENT)}
