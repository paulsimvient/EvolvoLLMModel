"""Local environment probes for Studio health."""
from __future__ import annotations

import importlib.metadata
import platform
import shutil
import sys
from typing import Any

import httpx

from evostrategy.studio import STUDIO_VERSION
from evostrategy.studio.paths import MATH_EXAMPLE, VENDOR_OE


def _pkg_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def probe_ollama(base: str = "http://127.0.0.1:11434") -> dict[str, Any]:
    try:
        r = httpx.get(f"{base}/api/tags", timeout=3.0)
        r.raise_for_status()
        models = [m.get("name") for m in r.json().get("models", [])]
        return {"ok": True, "base": base, "models": models}
    except Exception as e:  # noqa: BLE001 — status probe
        return {"ok": False, "base": base, "error": str(e)}


def probe_imports() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for mod, label in (
        ("openevolve", "openevolve"),
        ("numpy", "numpy"),
        ("scipy", "scipy"),
        ("pettingzoo", "pettingzoo"),
        ("mpe2", "mpe2"),
        ("pyspiel", "open-spiel"),
        ("fastapi", "fastapi"),
    ):
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", None) or _pkg_version(label)
            out[mod] = {"ok": True, "version": ver}
        except Exception as e:  # noqa: BLE001
            out[mod] = {"ok": False, "error": str(e)}
    if out.get("pyspiel", {}).get("ok"):
        import pyspiel

        out["pyspiel"]["registered_games"] = len(pyspiel.registered_names())
    return out


def collect_status() -> dict[str, Any]:
    ollama = probe_ollama()
    return {
        "studio_version": STUDIO_VERSION,
        "note": (
            "EvoStrategy Studio v0.4 was not found as a prior artifact in-repo; "
            "this surface is Studio 0.4.0 aligned with OpenEvolve 0.4.x."
        ),
        "platform": {
            "machine": platform.machine(),
            "system": platform.system(),
            "mac_ver": platform.mac_ver()[0],
            "python": sys.version.split()[0],
            "executable": sys.executable,
        },
        "tools": {
            "uv": bool(shutil.which("uv")),
            "ollama": bool(shutil.which("ollama")),
            "docker": bool(shutil.which("docker")),
            "colima": bool(shutil.which("colima")),
        },
        "packages": probe_imports(),
        "ollama": ollama,
        "openevolve_example": {
            "function_minimization": MATH_EXAMPLE.is_dir(),
            "vendor_tree": VENDOR_OE.is_dir(),
        },
        # execution_policy reports launch/execution *authority*, not package
        # install status (see packages / openevolve_example above).
        "execution_policy": {
            "generated_mpe2_eval": "HOLD",
            "math_discovery_openevolve": "HOLD",
            "scalar_expression_openevolve": "allowed_bounded",
            "sorting_network_openevolve": "allowed_bounded",
            "trusted_fixture_sim": "allowed",
            "openspiel_reference": "verification_only",
        },
    }
