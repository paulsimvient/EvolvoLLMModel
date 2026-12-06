"""Trusted interpreter for bounded lossless codec specifications.

Candidate source is never imported or executed. Only a codec() return literal
is accepted and interpreted by this module.
"""
from __future__ import annotations

import ast
from typing import Any

MAX_BYTES = 2048
MAX_NODES = 120
MAX_DEPTH = 16
MAX_PIPELINE = 4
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


def parse_codec_source(source: str) -> dict[str, Any]:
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
        fn.name != "codec"
        or fn.decorator_list
        or fn.returns is not None
        or getattr(fn, "type_params", ())
        or a.posonlyargs
        or a.kwonlyargs
        or a.vararg
        or a.kwarg
        or a.defaults
        or a.kw_defaults
        or a.args
        or len(fn.body) != 1
        or type(fn.body[0]) is not ast.Return
        or fn.body[0].value is None
    ):
        raise ValueError("expected def codec(): return literal")
    spec = _const(fn.body[0].value)
    if not isinstance(spec, dict):
        raise ValueError("codec must return a dict")
    return validate_spec(spec)


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    if spec.get("version") != 1:
        raise ValueError("unsupported codec version")
    pipeline = spec.get("pipeline")
    if not isinstance(pipeline, list) or not pipeline or len(pipeline) > MAX_PIPELINE:
        raise ValueError("invalid pipeline")
    cleaned = []
    for step in pipeline:
        if not isinstance(step, dict):
            raise ValueError("pipeline step must be a dict")
        op = step.get("op")
        if op not in ALLOWED_OPS:
            raise ValueError("unsupported op: " + str(op))
        cleaned.append({"op": op})
    return {"version": 1, "pipeline": cleaned}


def encode_rle(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray()
    prev = data[0]
    count = 1
    for byte in data[1:]:
        if byte == prev and count < 255:
            count += 1
            continue
        out.append(count)
        out.append(prev)
        prev = byte
        count = 1
    out.append(count)
    out.append(prev)
    return bytes(out)


def decode_rle(payload: bytes) -> bytes:
    if len(payload) % 2 != 0:
        raise ValueError("invalid rle payload")
    out = bytearray()
    for i in range(0, len(payload), 2):
        count = payload[i]
        value = payload[i + 1]
        out.extend([value] * count)
    return bytes(out)


def encode_nibble_pack(data: bytes) -> bytes:
    if any(b > 15 for b in data):
        raise ValueError("nibble_pack requires bytes < 16")
    out = bytearray()
    length = len(data)
    out.append((length >> 8) & 0xFF)
    out.append(length & 0xFF)
    for i in range(0, length, 2):
        hi = data[i]
        lo = data[i + 1] if i + 1 < length else 0
        out.append((hi << 4) | lo)
    return bytes(out)


def decode_nibble_pack(payload: bytes) -> bytes:
    if len(payload) < 2:
        raise ValueError("invalid nibble payload")
    length = (payload[0] << 8) | payload[1]
    body = payload[2:]
    out = bytearray()
    for packed in body:
        out.append((packed >> 4) & 0x0F)
        out.append(packed & 0x0F)
        if len(out) >= length:
            break
    return bytes(out[:length])


def apply_encode(spec: dict[str, Any], data: bytes) -> bytes:
    current = data
    for step in spec["pipeline"]:
        op = step["op"]
        if op == "identity":
            continue
        if op == "rle":
            current = encode_rle(current)
        elif op == "nibble_pack":
            current = encode_nibble_pack(current)
        else:
            raise ValueError("unsupported op")
    return current


def apply_decode(spec: dict[str, Any], payload: bytes) -> bytes:
    current = payload
    for step in reversed(spec["pipeline"]):
        op = step["op"]
        if op == "identity":
            continue
        if op == "rle":
            current = decode_rle(current)
        elif op == "nibble_pack":
            current = decode_nibble_pack(current)
        else:
            raise ValueError("unsupported op")
    return current


def roundtrip(spec: dict[str, Any], data: bytes) -> tuple[bytes, bytes, bool]:
    encoded = apply_encode(spec, data)
    decoded = apply_decode(spec, encoded)
    return encoded, decoded, decoded == data
