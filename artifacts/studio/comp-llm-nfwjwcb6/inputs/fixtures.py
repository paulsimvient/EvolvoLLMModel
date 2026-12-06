"""Fixed synthetic corpora for lossless reconstruction research.

These sequences are research fixtures with intentional run-length redundancy.
They are not natural language corpora and do not claim general-purpose
compression performance.
"""
from __future__ import annotations

# Long runs — favorable to RLE.
CORPUS_REPETITIVE = bytes([0] * 80 + [1] * 80 + [2] * 40 + [0] * 60 + [3] * 40)

# Alternating short runs still dominated by repeats.
CORPUS_STRUCTURED = (bytes([10] * 12 + [20] * 12 + [30] * 8)) * 8

# Nibble-range values in long runs (also RLE-friendly; nibble_pack optional).
CORPUS_NIBBLE = bytes([0] * 64 + [7] * 64 + [15] * 32 + [3] * 48)

FIXTURES: dict[str, bytes] = {
    "repetitive": CORPUS_REPETITIVE,
    "structured": CORPUS_STRUCTURED,
    "nibble": CORPUS_NIBBLE,
}


def all_fixtures() -> list[tuple[str, bytes]]:
    return list(FIXTURES.items())
