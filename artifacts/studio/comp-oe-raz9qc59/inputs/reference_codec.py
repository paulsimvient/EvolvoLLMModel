"""Known RLE reference construction — not an evolutionary discovery."""
from __future__ import annotations

from pathlib import Path

REFERENCE_ID = "rle_pipeline_v1"
REFERENCE_SOURCE = '''def codec():
    return {
        "version": 1,
        "pipeline": [
            {"op": "rle"},
        ],
    }
'''


def reference_record() -> dict:
    from hashlib import sha256
    import sys
    from pathlib import Path

    _dir = Path(__file__).resolve().parent
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))
    from independent_verify import verify_source

    digest = sha256(REFERENCE_SOURCE.encode("utf-8")).hexdigest()
    verification = verify_source(REFERENCE_SOURCE)
    return {
        "reference_id": REFERENCE_ID,
        "construction": "hand_authored_rle_pipeline",
        "evolutionary_discovery": False,
        "source": REFERENCE_SOURCE,
        "source_sha256": digest,
        "verification": verification,
    }


def write_reference_program(path: Path) -> None:
    path.write_text(REFERENCE_SOURCE, encoding="utf-8")
