"""Known compositional references — not evolutionary discoveries."""
from __future__ import annotations

from hashlib import sha256

IDENTITY_SOURCE = '''def transform():
    return {
        "version": 2,
        "composition": [
            {"transform": "identity", "params": {}},
        ],
    }
'''

RLE_SOURCE = '''def transform():
    return {
        "version": 2,
        "composition": [
            {"transform": "rle", "params": {}},
        ],
    }
'''

# Redundant rearrangement of RLE (identity wrappers) — syntactic novelty only.
RLE_PADDED_SOURCE = '''def transform():
    return {
        "version": 2,
        "composition": [
            {"transform": "identity", "params": {}},
            {"transform": "rle", "params": {}},
            {"transform": "identity", "params": {}},
        ],
    }
'''

# Composition with potential benefit: delta then RLE on smooth/run data.
DELTA_RLE_SOURCE = '''def transform():
    return {
        "version": 2,
        "composition": [
            {"transform": "delta", "params": {}},
            {"transform": "rle", "params": {}},
        ],
    }
'''

# Explicit overhead framing around RLE.
FRAMED_RLE_SOURCE = '''def transform():
    return {
        "version": 2,
        "composition": [
            {"transform": "rle", "params": {}},
            {"transform": "frame", "params": {"tag": 7}},
        ],
    }
'''

REFERENCES = {
    "identity": IDENTITY_SOURCE,
    "rle": RLE_SOURCE,
    "rle_padded_identity": RLE_PADDED_SOURCE,
    "delta_rle": DELTA_RLE_SOURCE,
    "framed_rle": FRAMED_RLE_SOURCE,
}


def reference_bundle() -> dict:
    import sys
    from pathlib import Path

    _dir = Path(__file__).resolve().parent
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))
    from independent_verify import verify_source
    from composition_analysis import analyze_pair

    items = {}
    for name, source in REFERENCES.items():
        items[name] = {
            "reference_id": "composition_" + name + "_v1",
            "construction": "hand_authored_typed_composition",
            "evolutionary_discovery": False,
            "source": source,
            "source_sha256": sha256(source.encode()).hexdigest(),
            "verification": verify_source(source),
        }
    items["rle_padded_vs_rle"] = analyze_pair(RLE_PADDED_SOURCE, RLE_SOURCE)
    items["delta_rle_vs_rle"] = analyze_pair(DELTA_RLE_SOURCE, RLE_SOURCE)
    return {
        "kind": "composition_reference_bundle",
        "items": {k: v for k, v in items.items() if k in REFERENCES},
        "analyses": {
            "rle_padded_vs_rle": items["rle_padded_vs_rle"],
            "delta_rle_vs_rle": items["delta_rle_vs_rle"],
        },
    }
