"""Independent reconstruction check for typed compositions.

Reimplements delta/rle/nibble/xor/frame without importing transform_runtime.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from datasets import assessment_fixtures, development_fixtures  # noqa: E402

MAX_BYTES = 3072
ALLOWED = frozenset({"identity", "delta", "rle", "nibble_pack", "xor_const", "frame"})


def _const(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.List):
        return [_const(elt) for elt in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_const(elt) for elt in node.elts)
    if isinstance(node, ast.Dict):
        out = {}
        for key, value in zip(node.keys, node.values, strict=True):
            if key is None:
                raise ValueError("dict unpacking not allowed")
            out[_const(key)] = _const(value)
        return out
    raise ValueError("non-literal")


def parse_spec(source: str) -> dict[str, Any]:
    if len(source.encode("utf-8")) > MAX_BYTES:
        raise ValueError("too large")
    tree = ast.parse(source, mode="exec")
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.FunctionDef:
        raise ValueError("expected transform")
    fn = tree.body[0]
    if fn.name != "transform" or len(fn.body) != 1 or type(fn.body[0]) is not ast.Return:
        raise ValueError("expected def transform(): return literal")
    spec = _const(fn.body[0].value)
    if not isinstance(spec, dict) or spec.get("version") != 2:
        raise ValueError("bad version")
    composition = spec.get("composition")
    if not isinstance(composition, list) or not composition:
        raise ValueError("bad composition")
    steps = []
    for step in composition:
        if not isinstance(step, dict) or step.get("transform") not in ALLOWED:
            raise ValueError("bad step")
        params = step.get("params") if isinstance(step.get("params"), dict) else {}
        name = step["transform"]
        if name == "xor_const":
            if type(params.get("mask")) is not int or not 0 <= params["mask"] <= 255:
                raise ValueError("bad mask")
        if name == "frame":
            if type(params.get("tag")) is not int or not 0 <= params["tag"] <= 255:
                raise ValueError("bad tag")
        steps.append({"transform": name, "params": dict(params)})
    return {"version": 2, "composition": steps}


def _enc_delta(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray([data[0]])
    for i in range(1, len(data)):
        out.append((data[i] - data[i - 1]) % 256)
    return bytes(out)


def _dec_delta(payload: bytes) -> bytes:
    if not payload:
        return b""
    out = bytearray([payload[0]])
    for i in range(1, len(payload)):
        out.append((out[-1] + payload[i]) % 256)
    return bytes(out)


def _enc_rle(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray()
    prev, count = data[0], 1
    for byte in data[1:]:
        if byte == prev and count < 255:
            count += 1
        else:
            out.extend((count, prev))
            prev, count = byte, 1
    out.extend((count, prev))
    return bytes(out)


def _dec_rle(payload: bytes) -> bytes:
    if len(payload) % 2:
        raise ValueError("rle")
    out = bytearray()
    for i in range(0, len(payload), 2):
        out.extend([payload[i + 1]] * payload[i])
    return bytes(out)


def _enc_nibble(data: bytes) -> bytes:
    if any(b > 15 for b in data):
        raise ValueError("nibble")
    out = bytearray([(len(data) >> 8) & 0xFF, len(data) & 0xFF])
    for i in range(0, len(data), 2):
        hi = data[i]
        lo = data[i + 1] if i + 1 < len(data) else 0
        out.append((hi << 4) | lo)
    return bytes(out)


def _dec_nibble(payload: bytes) -> bytes:
    length = (payload[0] << 8) | payload[1]
    out = bytearray()
    for packed in payload[2:]:
        out.append((packed >> 4) & 0x0F)
        out.append(packed & 0x0F)
    return bytes(out[:length])


def _apply(spec: dict[str, Any], data: bytes, reverse: bool = False) -> bytes:
    steps = list(reversed(spec["composition"])) if reverse else spec["composition"]
    current = data
    for step in steps:
        name, params = step["transform"], step["params"]
        if name == "identity":
            continue
        if name == "delta":
            current = _dec_delta(current) if reverse else _enc_delta(current)
        elif name == "rle":
            current = _dec_rle(current) if reverse else _enc_rle(current)
        elif name == "nibble_pack":
            current = _dec_nibble(current) if reverse else _enc_nibble(current)
        elif name == "xor_const":
            mask = params["mask"]
            current = bytes(b ^ mask for b in current)
        elif name == "frame":
            if reverse:
                if len(current) < 3 or current[0] != params["tag"]:
                    raise ValueError("frame")
                length = (current[1] << 8) | current[2]
                body = current[3:]
                if len(body) != length:
                    raise ValueError("frame len")
                current = body
            else:
                current = bytes([params["tag"], (len(current) >> 8) & 0xFF, len(current) & 0xFF]) + current
        else:
            raise ValueError(name)
    return current


def _check_partition(spec: dict[str, Any], fixtures: list[tuple[str, bytes]]) -> dict[str, Any]:
    original = encoded_total = passed = 0
    details = []
    for name, data in fixtures:
        try:
            encoded = _apply(spec, data, reverse=False)
            decoded = _apply(spec, encoded, reverse=True)
            ok = decoded == data
        except (ValueError, TypeError):
            encoded = data
            ok = False
        original += len(data)
        encoded_total += len(encoded)
        passed += int(ok)
        details.append({"fixture": name, "exact": ok, "encoded_bytes": len(encoded)})
    exact = passed == len(details) and bool(details)
    return {
        "exact_reconstruction": exact,
        "fixtures_passed": passed,
        "fixtures_total": len(details),
        "original_bytes": original,
        "encoded_bytes": encoded_total,
        "compression_ratio": (original / encoded_total) if exact and encoded_total else 0.0,
        "details": details,
    }


def verify_source(source: str) -> dict[str, Any]:
    try:
        spec = parse_spec(source)
    except (ValueError, SyntaxError, TypeError) as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "exact_reconstruction": False,
            "implementation": "independent_composition_verify_v1",
        }
    development = _check_partition(spec, development_fixtures())
    assessment = _check_partition(spec, assessment_fixtures())
    return {
        "status": "verified" if development["exact_reconstruction"] else "failed",
        "exact_reconstruction": development["exact_reconstruction"],
        "development": development,
        "assessment": assessment,
        "generalizes_exact": assessment["exact_reconstruction"],
        "fixtures_passed": development["fixtures_passed"],
        "fixtures_total": development["fixtures_total"],
        "original_bytes": development["original_bytes"],
        "encoded_bytes": development["encoded_bytes"],
        "compression_ratio": development["compression_ratio"],
        "implementation": "independent_composition_verify_v1",
        "evolutionary_discovery": False,
    }


def verify_file(path: str | Path) -> dict[str, Any]:
    return verify_source(Path(path).read_text(encoding="utf-8"))
