"""Trusted interpreter for typed reversible byte transformations.

Candidates return a literal transform() specification. Source is never executed.
Transforms declare pure data contracts; composition is type-checked.
"""
from __future__ import annotations

import ast
from typing import Any

MAX_BYTES = 3072
MAX_NODES = 160
MAX_DEPTH = 18
MAX_COMPOSITION = 6

# Explicit computational contracts for pure data transformations.
TRANSFORM_CONTRACTS: dict[str, dict[str, Any]] = {
    "identity": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {},
        "overhead_model": "none",
    },
    "delta": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {},
        "overhead_model": "none",
        "note": "Adjacent-byte differences modulo 256.",
    },
    "rle": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {},
        "overhead_model": "pair_per_run",
    },
    "nibble_pack": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {},
        "precondition": "alphabet_le_16",
        "overhead_model": "length_prefix_2",
    },
    "xor_const": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {"mask": {"type": "int", "min": 0, "max": 255}},
        "overhead_model": "none",
    },
    "frame": {
        "domain": "bytes",
        "codomain": "bytes",
        "reversible": True,
        "params": {"tag": {"type": "int", "min": 0, "max": 255}},
        "overhead_model": "frame_header_3",
        "note": "Explicit representation overhead: tag + 16-bit length.",
    },
}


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
    raise ValueError("non-literal transform specification")


def parse_transform_source(source: str) -> dict[str, Any]:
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
        fn.name != "transform"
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
        raise ValueError("expected def transform(): return literal")
    spec = _const(fn.body[0].value)
    if not isinstance(spec, dict):
        raise ValueError("transform must return a dict")
    return validate_spec(spec)


def _validate_params(name: str, params: dict[str, Any]) -> dict[str, Any]:
    contract = TRANSFORM_CONTRACTS[name]
    allowed = contract.get("params") or {}
    if set(params) - set(allowed):
        raise ValueError("unexpected params for " + name)
    cleaned: dict[str, Any] = {}
    for key, schema in allowed.items():
        if key not in params:
            raise ValueError("missing param: " + key)
        value = params[key]
        if schema["type"] == "int":
            if type(value) is not int or not schema["min"] <= value <= schema["max"]:
                raise ValueError("invalid int param: " + key)
            cleaned[key] = value
        else:
            raise ValueError("unsupported param schema")
    return cleaned


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    if spec.get("version") != 2:
        raise ValueError("unsupported transform version; expected 2")
    composition = spec.get("composition")
    if not isinstance(composition, list) or not composition or len(composition) > MAX_COMPOSITION:
        raise ValueError("invalid composition")
    steps = []
    current_type = "bytes"
    for raw in composition:
        if not isinstance(raw, dict):
            raise ValueError("composition step must be a dict")
        name = raw.get("transform")
        if name not in TRANSFORM_CONTRACTS:
            raise ValueError("unknown transform: " + str(name))
        contract = TRANSFORM_CONTRACTS[name]
        if contract["domain"] != current_type:
            raise ValueError("type mismatch before " + name)
        params = raw.get("params") if isinstance(raw.get("params"), dict) else {}
        cleaned_params = _validate_params(name, params)
        steps.append({"transform": name, "params": cleaned_params, "contract": {
            "domain": contract["domain"],
            "codomain": contract["codomain"],
            "reversible": contract["reversible"],
            "overhead_model": contract["overhead_model"],
        }})
        current_type = contract["codomain"]
    if current_type != "bytes":
        raise ValueError("composition must end as bytes")
    return {
        "version": 2,
        "contract": {"domain": "bytes", "codomain": "bytes", "reversible": True},
        "composition": steps,
    }


def structural_fingerprint(spec: dict[str, Any]) -> str:
    """Normalized structural identity (ignores source formatting)."""
    import hashlib
    import json

    normalized = {
        "version": spec["version"],
        "composition": [
            {"transform": s["transform"], "params": s["params"]} for s in spec["composition"]
        ],
    }
    # Drop redundant leading/trailing identity for structural comparison of benefit,
    # but keep them in the fingerprint used for equivalence of *representations* structure.
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def simplify_redundant(spec: dict[str, Any]) -> dict[str, Any]:
    """Remove identity no-ops; detect trivial rearrangements."""
    steps = [s for s in spec["composition"] if s["transform"] != "identity"]
    if not steps:
        steps = [{"transform": "identity", "params": {}, "contract": TRANSFORM_CONTRACTS["identity"]}]
    return {
        "version": 2,
        "contract": spec["contract"],
        "composition": [
            {
                "transform": s["transform"],
                "params": s["params"],
                "contract": TRANSFORM_CONTRACTS[s["transform"]],
            }
            for s in steps
        ],
    }


def encode_delta(data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray([data[0]])
    for i in range(1, len(data)):
        out.append((data[i] - data[i - 1]) % 256)
    return bytes(out)


def decode_delta(payload: bytes) -> bytes:
    if not payload:
        return b""
    out = bytearray([payload[0]])
    for i in range(1, len(payload)):
        out.append((out[-1] + payload[i]) % 256)
    return bytes(out)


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
        out.extend((count, prev))
        prev = byte
        count = 1
    out.extend((count, prev))
    return bytes(out)


def decode_rle(payload: bytes) -> bytes:
    if len(payload) % 2:
        raise ValueError("invalid rle")
    out = bytearray()
    for i in range(0, len(payload), 2):
        out.extend([payload[i + 1]] * payload[i])
    return bytes(out)


def encode_nibble(data: bytes) -> bytes:
    if any(b > 15 for b in data):
        raise ValueError("nibble precondition failed")
    out = bytearray([(len(data) >> 8) & 0xFF, len(data) & 0xFF])
    for i in range(0, len(data), 2):
        hi = data[i]
        lo = data[i + 1] if i + 1 < len(data) else 0
        out.append((hi << 4) | lo)
    return bytes(out)


def decode_nibble(payload: bytes) -> bytes:
    length = (payload[0] << 8) | payload[1]
    out = bytearray()
    for packed in payload[2:]:
        out.append((packed >> 4) & 0x0F)
        out.append(packed & 0x0F)
    return bytes(out[:length])


def encode_xor(data: bytes, mask: int) -> bytes:
    return bytes(b ^ mask for b in data)


def decode_xor(payload: bytes, mask: int) -> bytes:
    return encode_xor(payload, mask)


def encode_frame(data: bytes, tag: int) -> bytes:
    if len(data) > 65535:
        raise ValueError("frame too large")
    return bytes([tag, (len(data) >> 8) & 0xFF, len(data) & 0xFF]) + data


def decode_frame(payload: bytes, tag: int) -> bytes:
    if len(payload) < 3 or payload[0] != tag:
        raise ValueError("bad frame")
    length = (payload[1] << 8) | payload[2]
    body = payload[3:]
    if len(body) != length:
        raise ValueError("frame length mismatch")
    return body


def apply_encode(spec: dict[str, Any], data: bytes) -> tuple[bytes, dict[str, int]]:
    current = data
    overhead = {"header_bytes": 0, "payload_bytes": 0, "total_encoded": 0}
    for step in spec["composition"]:
        name = step["transform"]
        params = step["params"]
        before = len(current)
        if name == "identity":
            pass
        elif name == "delta":
            current = encode_delta(current)
        elif name == "rle":
            current = encode_rle(current)
        elif name == "nibble_pack":
            current = encode_nibble(current)
            overhead["header_bytes"] += 2
        elif name == "xor_const":
            current = encode_xor(current, params["mask"])
        elif name == "frame":
            current = encode_frame(current, params["tag"])
            overhead["header_bytes"] += 3
        else:
            raise ValueError("unsupported transform")
        if name == "frame":
            overhead["payload_bytes"] = before
    overhead["total_encoded"] = len(current)
    overhead["original_bytes"] = len(data)
    return current, overhead


def apply_decode(spec: dict[str, Any], payload: bytes) -> bytes:
    current = payload
    for step in reversed(spec["composition"]):
        name = step["transform"]
        params = step["params"]
        if name == "identity":
            continue
        if name == "delta":
            current = decode_delta(current)
        elif name == "rle":
            current = decode_rle(current)
        elif name == "nibble_pack":
            current = decode_nibble(current)
        elif name == "xor_const":
            current = decode_xor(current, params["mask"])
        elif name == "frame":
            current = decode_frame(current, params["tag"])
        else:
            raise ValueError("unsupported transform")
    return current


def roundtrip(spec: dict[str, Any], data: bytes) -> tuple[bytes, bytes, bool, dict[str, int]]:
    encoded, overhead = apply_encode(spec, data)
    decoded = apply_decode(spec, encoded)
    return encoded, decoded, decoded == data, overhead
