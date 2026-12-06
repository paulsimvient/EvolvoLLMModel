"""Pure eight-wire sorting-network benchmark; candidate source is inert data."""
from __future__ import annotations

import ast
import hashlib
import itertools
import json
import os
import random
from pathlib import Path

WIDTH = 8
MAX_COMPARATORS = 64
MAX_BYTES = 4096
BINARY = tuple(itertools.product((0, 1), repeat=WIDTH))
_rng = random.Random(20261206)
_indices = list(range(len(BINARY)))
_rng.shuffle(_indices)
TRAINING = tuple(BINARY[i] for i in _indices[:128])
HELD_OUT = tuple(BINARY[i] for i in _indices[128:])
INTEGER_REVIEW = (
    (9, -1, 4, 4, 0, 20, -5, 3), (8, 7, 6, 5, 4, 3, 2, 1),
    (1, 1, 1, 1, 1, 1, 1, 1), (-8, 7, -6, 5, -4, 3, -2, 1),
)


def parse(source: str):
    if len(source.encode("utf-8")) > MAX_BYTES:
        raise ValueError("source exceeds byte limit")
    tree = ast.parse(source)
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.FunctionDef:
        raise ValueError("expected one function")
    fn = tree.body[0]
    a = fn.args
    if (fn.name != "sort_network" or fn.decorator_list or fn.returns is not None
            or getattr(fn, "type_params", ()) or a.args or a.posonlyargs
            or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or a.kw_defaults
            or len(fn.body) != 1 or type(fn.body[0]) is not ast.Return):
        raise ValueError("expected def sort_network(): return literal list")
    val = fn.body[0].value
    if type(val) is not ast.List or len(val.elts) > MAX_COMPARATORS:
        raise ValueError("expected bounded literal comparator list")
    pairs = []
    for item in val.elts:
        if type(item) not in (ast.Tuple, ast.List) or len(item.elts) != 2:
            raise ValueError("invalid comparator")
        if any(type(n) is not ast.Constant or type(n.value) is not int for n in item.elts):
            raise ValueError("wire indices must be integer literals")
        i, j = (n.value for n in item.elts)
        if not 0 <= i < j < WIDTH:
            raise ValueError("wire indices out of range or order")
        pairs.append((i, j))
    return tuple(pairs)


def apply(network, values):
    state = list(values)
    for i, j in network:
        if state[i] > state[j]:
            state[i], state[j] = state[j], state[i]
    return state


def _metrics(network):
    passed = sum(apply(network, row) == sorted(row) for row in TRAINING)
    accuracy = passed / len(TRAINING)
    score = accuracy if passed < len(TRAINING) else 1 + (MAX_COMPARATORS - len(network)) / MAX_COMPARATORS
    return {"combined_score": score, "train_accuracy": accuracy,
            "train_passed": passed, "train_cases": len(TRAINING),
            "comparators": len(network), "valid_network": 1.0}


def _record(source, metrics, error=None):
    path = os.environ.get("EVOSTRATEGY_EVAL_LEDGER")
    if not path:
        return
    data = json.dumps({"source": source,
                       "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
                       "metrics": metrics, "error": error}, allow_nan=False) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def evaluate(program_path: str) -> dict:
    source = ""
    error = None
    try:
        with Path(program_path).open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("source exceeds byte limit")
        source = raw.decode("utf-8")
        metrics = _metrics(parse(source))
    except (OSError, UnicodeError, SyntaxError, ValueError, RecursionError) as exc:
        error = str(exc)
        metrics = {"combined_score": 0.0, "valid_network": 0.0}
    _record(source, metrics, error)
    return metrics


def inspect_source(source: str, *, validation: bool = False) -> dict:
    network = parse(source)
    result = {"metrics": _metrics(network), "comparators": [list(p) for p in network],
              "observations": [{"input": list(row), "expected": sorted(row),
                                "output": apply(network, row)} for row in TRAINING[:12]]}
    if validation:
        passed = sum(apply(network, row) == sorted(row) for row in HELD_OUT)
        full = sum(apply(network, row) == sorted(row) for row in BINARY)
        integer = sum(apply(network, row) == sorted(row) for row in INTEGER_REVIEW)
        result["validation"] = {"held_out_passed": passed, "held_out_cases": len(HELD_OUT),
                                "exhaustive_binary_passed": full, "exhaustive_binary_cases": len(BINARY),
                                "integer_passed": integer, "integer_cases": len(INTEGER_REVIEW),
                                "zero_one_verified": full == len(BINARY)}
        result["observations"] += [{"input": list(row), "expected": sorted(row),
                                    "output": apply(network, row), "held_out": True}
                                   for row in INTEGER_REVIEW]
    return result


def review(program_path: str) -> dict:
    return inspect_source(Path(program_path).read_text(encoding="utf-8"), validation=True)["validation"]
