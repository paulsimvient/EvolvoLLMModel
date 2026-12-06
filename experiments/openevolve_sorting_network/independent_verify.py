"""Independently implemented sorting-network verification.

This module intentionally reimplements parse/apply/check without importing the
OpenEvolve fitness evaluator. Agreement with recorded metrics is evidence of
consistency, not authenticity or evolutionary success.
"""
from __future__ import annotations

import ast
import itertools
from pathlib import Path

WIDTH = 8
MAX_COMPARATORS = 64
MAX_BYTES = 4096
# Deterministic full binary space (same mathematical universe as the benchmark).
BINARY = tuple(itertools.product((0, 1), repeat=WIDTH))
INTEGER_CASES = (
    (9, -1, 4, 4, 0, 20, -5, 3),
    (8, 7, 6, 5, 4, 3, 2, 1),
    (1, 1, 1, 1, 1, 1, 1, 1),
    (-8, 7, -6, 5, -4, 3, -2, 1),
)


def parse_network(text: str) -> tuple[tuple[int, int], ...]:
    raw = text.encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("source too large")
    tree = ast.parse(text)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("expected one function")
    fn = tree.body[0]
    args = fn.args
    if (
        fn.name != "sort_network"
        or fn.decorator_list
        or fn.returns is not None
        or getattr(fn, "type_params", ())
        or args.args
        or args.posonlyargs
        or args.kwonlyargs
        or args.vararg
        or args.kwarg
        or args.defaults
        or args.kw_defaults
        or len(fn.body) != 1
        or not isinstance(fn.body[0], ast.Return)
        or fn.body[0].value is None
    ):
        raise ValueError("invalid sort_network shape")
    node = fn.body[0].value
    if not isinstance(node, ast.List) or len(node.elts) > MAX_COMPARATORS:
        raise ValueError("invalid comparator list")
    pairs: list[tuple[int, int]] = []
    for elt in node.elts:
        if not isinstance(elt, (ast.Tuple, ast.List)) or len(elt.elts) != 2:
            raise ValueError("invalid pair")
        vals = []
        for part in elt.elts:
            if not isinstance(part, ast.Constant) or type(part.value) is not int:
                raise ValueError("non-integer wire")
            vals.append(part.value)
        i, j = vals
        if not (0 <= i < j < WIDTH):
            raise ValueError("unordered or out-of-range wires")
        pairs.append((i, j))
    return tuple(pairs)


def run_network(pairs: tuple[tuple[int, int], ...], values: tuple[int, ...] | list[int]) -> list[int]:
    buf = list(values)
    for left, right in pairs:
        if buf[left] > buf[right]:
            buf[left], buf[right] = buf[right], buf[left]
    return buf


def verify_source(source: str) -> dict:
    """Exhaustive binary + integer verification; no fitness/compactness scoring."""
    try:
        pairs = parse_network(source)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return {
            "status": "invalid",
            "error": str(exc),
            "exhaustive_binary_passed": 0,
            "exhaustive_binary_cases": len(BINARY),
            "integer_passed": 0,
            "integer_cases": len(INTEGER_CASES),
            "zero_one_verified": False,
            "comparators": None,
            "implementation": "independent_verify_v1",
        }
    binary_ok = 0
    for row in BINARY:
        if run_network(pairs, row) == sorted(row):
            binary_ok += 1
    int_ok = sum(1 for row in INTEGER_CASES if run_network(pairs, row) == sorted(row))
    return {
        "status": "verified" if binary_ok == len(BINARY) else "incorrect",
        "error": None,
        "exhaustive_binary_passed": binary_ok,
        "exhaustive_binary_cases": len(BINARY),
        "integer_passed": int_ok,
        "integer_cases": len(INTEGER_CASES),
        "zero_one_verified": binary_ok == len(BINARY),
        "comparators": len(pairs),
        "implementation": "independent_verify_v1",
    }


def verify_file(path: str | Path) -> dict:
    return verify_source(Path(path).read_text(encoding="utf-8"))
