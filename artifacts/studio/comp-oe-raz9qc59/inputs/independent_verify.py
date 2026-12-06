"""Independent lossless reconstruction check.

Reimplements RLE / nibble packing without importing the trusted evaluator runtime.
Used to cross-check exact reconstruction claims.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from fixtures import all_fixtures  # noqa: E402

MAX_BYTES = 2048
ALLOWED_OPS = frozenset({"identity", "rle", "nibble_pack"})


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
    raise ValueError("non-literal codec specification")


def parse_spec(source: str) -> dict[str, Any]:
    if len(source.encode("utf-8")) > MAX_BYTES:
        raise ValueError("candidate too large")
    tree = ast.parse(source, mode="exec")
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.FunctionDef:
        raise ValueError("expected codec function")
    fn = tree.body[0]
    if fn.name != "codec" or len(fn.body) != 1 or type(fn.body[0]) is not ast.Return:
        raise ValueError("expected def codec(): return literal")
    spec = _const(fn.body[0].value)
    if not isinstance(spec, dict) or spec.get("version") != 1:
        raise ValueError("invalid spec")
    pipeline = spec.get("pipeline")
    if not isinstance(pipeline, list) or not pipeline:
        raise ValueError("invalid pipeline")
    steps = []
    for step in pipeline:
        if not isinstance(step, dict) or step.get("op") not in ALLOWED_OPS:
            raise ValueError("unsupported op")
        steps.append({"op": step["op"]})
    return {"version": 1, "pipeline": steps}


def _rle_encode(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray()
    prev = data[0]
    count = 1
    for byte in data[1:]:
        if byte == prev and count < 255:
            count += 1
        else:
            out.extend((count, prev))
            prev = byte
            count = 1
    out.extend((count, prev))
    return bytes(out)


def _rle_decode(payload: bytes) -> bytes:
    if len(payload) % 2:
        raise ValueError("bad rle")
    out = bytearray()
    for i in range(0, len(payload), 2):
        out.extend([payload[i + 1]] * payload[i])
    return bytes(out)


def _nibble_encode(data: bytes) -> bytes:
    if any(b > 15 for b in data):
        raise ValueError("nibble range")
    out = bytearray([(len(data) >> 8) & 0xFF, len(data) & 0xFF])
    for i in range(0, len(data), 2):
        hi = data[i]
        lo = data[i + 1] if i + 1 < len(data) else 0
        out.append((hi << 4) | lo)
    return bytes(out)


def _nibble_decode(payload: bytes) -> bytes:
    length = (payload[0] << 8) | payload[1]
    out = bytearray()
    for packed in payload[2:]:
        out.append((packed >> 4) & 0x0F)
        out.append(packed & 0x0F)
    return bytes(out[:length])


def verify_source(source: str) -> dict[str, Any]:
    try:
        spec = parse_spec(source)
    except (ValueError, SyntaxError, TypeError) as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "exact_reconstruction": False,
            "implementation": "independent_lossless_verify_v1",
        }
    original = 0
    encoded_total = 0
    passed = 0
    details = []
    for name, data in all_fixtures():
        current = data
        try:
            for step in spec["pipeline"]:
                op = step["op"]
                if op == "identity":
                    continue
                if op == "rle":
                    current = _rle_encode(current)
                elif op == "nibble_pack":
                    current = _nibble_encode(current)
            encoded = current
            current = encoded
            for step in reversed(spec["pipeline"]):
                op = step["op"]
                if op == "identity":
                    continue
                if op == "rle":
                    current = _rle_decode(current)
                elif op == "nibble_pack":
                    current = _nibble_decode(current)
            ok = current == data
        except (ValueError, TypeError):
            encoded = data
            ok = False
        original += len(data)
        encoded_total += len(encoded)
        passed += int(ok)
        details.append({"fixture": name, "exact": ok, "encoded_bytes": len(encoded)})
    exact = passed == len(details) and bool(details)
    return {
        "status": "verified" if exact else "failed",
        "exact_reconstruction": exact,
        "fixtures_passed": passed,
        "fixtures_total": len(details),
        "original_bytes": original,
        "encoded_bytes": encoded_total,
        "compression_ratio": (original / encoded_total) if exact and encoded_total else 0.0,
        "details": details,
        "implementation": "independent_lossless_verify_v1",
        "evolutionary_discovery": False,
    }


def verify_file(path: str | Path) -> dict[str, Any]:
    return verify_source(Path(path).read_text(encoding="utf-8"))
