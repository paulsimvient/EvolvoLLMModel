"""OpenEvolve evaluator for one fixed scalar representation benchmark.

Candidate text is data: never import, compile for execution, eval or exec it.
Only a single predict(x) return expression in a bounded arithmetic grammar is
accepted. No environment, agent, policy, file access, or control interface.
"""
from __future__ import annotations

import ast
import math
from pathlib import Path

MAX_BYTES = 1024
MAX_NODES = 48
MAX_DEPTH = 12
MAX_MAGNITUDE = 1_000_000.0
TRAIN_X = (-2.0, -1.0, 0.0, 1.0, 2.0)
HELD_OUT_X = (-1.5, -0.5, 0.5, 1.5)


def _bounded(value: float) -> float:
    if not math.isfinite(value) or abs(value) > MAX_MAGNITUDE:
        raise ValueError("arithmetic magnitude exceeded")
    return value


def _arithmetic(node: ast.AST, x: float, depth: int = 0) -> float:
    if depth > MAX_DEPTH:
        raise ValueError("expression too deep")
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if abs(node.value) > MAX_MAGNITUDE:
            raise ValueError("literal too large")
        return _bounded(float(node.value))
    if isinstance(node, ast.Name) and node.id == "x" and isinstance(node.ctx, ast.Load):
        return x
    if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
        v = _arithmetic(node.operand, x, depth + 1)
        return _bounded(v if isinstance(node.op, ast.UAdd) else -v)
    if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult):
        a = _arithmetic(node.left, x, depth + 1)
        b = _arithmetic(node.right, x, depth + 1)
        if isinstance(node.op, ast.Add):
            return _bounded(a + b)
        if isinstance(node.op, ast.Sub):
            return _bounded(a - b)
        return _bounded(a * b)
    raise ValueError("outside fixed arithmetic grammar")


def _expression(path: str | Path) -> ast.AST:
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("candidate too large")
    return _parse_source(raw.decode("utf-8"))


def _parse_source(source: str) -> ast.AST:
    if len(source.encode("utf-8")) > MAX_BYTES:
        raise ValueError("candidate too large")
    tree = ast.parse(source, mode="exec")
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ValueError("too many syntax nodes")
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.FunctionDef:
        raise ValueError("expected exactly one function")
    fn = tree.body[0]
    a = fn.args
    if (
        fn.name != "predict" or fn.decorator_list or fn.returns is not None
        or getattr(fn, "type_params", ()) or a.posonlyargs or a.kwonlyargs
        or a.vararg or a.kwarg or a.defaults or a.kw_defaults
        or len(a.args) != 1 or a.args[0].arg != "x"
        or a.args[0].annotation is not None
        or len(fn.body) != 1 or type(fn.body[0]) is not ast.Return
        or fn.body[0].value is None
    ):
        raise ValueError("expected def predict(x): return expression")
    return fn.body[0].value


def _rmse(expr: ast.AST, xs: tuple[float, ...]) -> float:
    return math.sqrt(math.fsum((_arithmetic(expr, x) - x*x)**2 for x in xs) / len(xs))


def evaluate(program_path: str) -> dict[str, float]:
    """Native OpenEvolve evaluator entry. Training score only."""
    try:
        expr = _expression(program_path)
        err = _rmse(expr, TRAIN_X)
        return {"combined_score": 1.0 / (1.0 + err), "train_rmse": err, "valid_expression": 1.0}
    except (OSError, UnicodeError, SyntaxError, ValueError, OverflowError, RecursionError):
        return {"combined_score": 0.0, "valid_expression": 0.0}


def review(program_path: str) -> dict[str, float]:
    """Separate post-run check; held-out data is not sent to the evolution engine."""
    expr = _expression(program_path)
    result = evaluate(program_path)
    if result["valid_expression"] != 1.0:
        raise ValueError("invalid expression")
    return {**result, "held_out_rmse": _rmse(expr, HELD_OUT_X)}


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description="Review the fixed scalar benchmark's recorded source.")
    parser.add_argument("program_path")
    print(json.dumps(review(parser.parse_args().program_path), indent=2, allow_nan=False))

def inspect_source(source: str, *, validation: bool = False) -> dict:
    expr = _parse_source(source)
    err = _rmse(expr, TRAIN_X)
    result = {"metrics": {"combined_score": 1 / (1 + err), "train_rmse": err},
              "observations": [{"input": [x], "expected": [x*x],
                                "output": [_arithmetic(expr, x)]} for x in TRAIN_X]}
    if validation:
        result["validation"] = {"held_out_rmse": _rmse(expr, HELD_OUT_X)}
        result["observations"] += [{"input": [x], "expected": [x*x],
                                    "output": [_arithmetic(expr, x)], "held_out": True}
                                   for x in HELD_OUT_X]
    return result
