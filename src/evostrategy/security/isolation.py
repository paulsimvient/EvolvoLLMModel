"""Fail-closed isolation gate for untrusted generated code (Phase 0.1)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class IsolationUnavailableError(RuntimeError):
    """Raised when untrusted code cannot be run because isolation is unavailable."""


@dataclass(frozen=True)
class IsolationStatus:
    available: bool
    mechanism: str
    detail: str


def docker_available() -> IsolationStatus:
    docker = shutil.which("docker")
    if not docker:
        return IsolationStatus(False, "none", "docker binary not found")
    try:
        proc = subprocess.run(
            [docker, "info"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return IsolationStatus(False, "docker", f"docker info failed: {exc}")
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        tail = err[-1] if err else f"exit {proc.returncode}"
        return IsolationStatus(False, "docker", tail)
    return IsolationStatus(True, "docker", "docker info ok")


def require_isolation_for_untrusted(*, trusted_fixture: bool = False) -> IsolationStatus:
    """Fail closed for untrusted code when container isolation is unavailable."""
    if trusted_fixture:
        return IsolationStatus(True, "trusted_fixture", "explicit trusted fixture; not untrusted code")
    status = docker_available()
    if not status.available:
        raise IsolationUnavailableError(
            "Refusing to execute untrusted generated Python: hardened container isolation "
            f"unavailable ({status.detail}). Ordinary subprocess fallback is forbidden."
        )
    return status


def _colima_visible_tempdir(prefix: str) -> tempfile.TemporaryDirectory:
    """Create a tempdir under $HOME so Colima/Docker Desktop can bind-mount it.

    System ``/tmp`` and ``/var/folders`` are often invisible inside Colima VMs.
    """
    base = Path.home() / ".cache" / "evostrategy_docker_work"
    base.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(prefix=prefix, dir=str(base))


def run_untrusted_python_in_docker(
    *,
    code: str,
    payload: dict[str, Any],
    image: str = "python:3.12-slim",
    timeout_s: int = 60,
    mem_limit: str = "512m",
    cpus: str = "1.0",
) -> dict[str, Any]:
    """Execute untrusted code inside a hardened Docker container.

    Contract: candidate module must define ``evaluate_payload(payload) -> dict``.
    Network disabled; capabilities dropped; memory/cpu/pids limited; read-only root
    with tmpfs workdir.
    """
    status = require_isolation_for_untrusted(trusted_fixture=False)
    docker = shutil.which("docker")
    assert docker is not None

    with _colima_visible_tempdir("evostrategy_iso_") as tmp:
        work = Path(tmp)
        (work / "candidate.py").write_text(code, encoding="utf-8")
        (work / "payload.json").write_text(json.dumps(payload), encoding="utf-8")
        runner = '''
import json, traceback
from pathlib import Path
payload = json.loads(Path("/work/payload.json").read_text())
ns = {}
code = Path("/work/candidate.py").read_text()
try:
    exec(compile(code, "candidate.py", "exec"), ns, ns)
    if "evaluate_payload" not in ns:
        raise RuntimeError("candidate missing evaluate_payload(payload)")
    result = ns["evaluate_payload"](payload)
    if not isinstance(result, dict):
        raise RuntimeError("evaluate_payload must return dict")
    Path("/work/result.json").write_text(json.dumps({"ok": True, "result": result}))
except Exception as e:
    Path("/work/result.json").write_text(json.dumps({
        "ok": False,
        "error": str(e),
        "traceback": traceback.format_exc(),
    }))
'''
        (work / "runner.py").write_text(runner, encoding="utf-8")

        cmd = [
            docker,
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--memory",
            mem_limit,
            "--cpus",
            cpus,
            "--pids-limit",
            "256",
            "--security-opt",
            "no-new-privileges",
            "--cap-drop",
            "ALL",
            "-e",
            "SDL_VIDEODRIVER=dummy",
            "-e",
            "PYGAME_HIDE_SUPPORT_PROMPT=1",
            "-v",
            f"{work}:/work:rw",
            "-w",
            "/work",
            image,
            "python",
            "/work/runner.py",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s, check=False)
        result_path = work / "result.json"
        if not result_path.exists():
            return {
                "ok": False,
                "isolation": status.mechanism,
                "error": "no result.json from container",
                "stdout": proc.stdout[-2000:],
                "stderr": proc.stderr[-2000:],
                "returncode": proc.returncode,
            }
        data = json.loads(result_path.read_text(encoding="utf-8"))
        data["isolation"] = status.mechanism
        data["docker_returncode"] = proc.returncode
        return data


def run_untrusted_policy_file_in_docker(
    *,
    candidate_path: Path | str,
    image: str = "evostrategy-phase01-evaluator:latest",
    seeds: str = "0,1,2",
    max_steps: int = 25,
    timeout_s: int = 90,
    mem_limit: str = "512m",
    cpus: str = "1.0",
) -> dict[str, Any]:
    """Evaluate an untrusted select_action policy via the trusted MPE2 harness in Docker.

    Fail-closed: raises IsolationUnavailableError when Docker is unavailable.
    Ordinary host/subprocess execution of untrusted candidates is forbidden.
    """
    status = require_isolation_for_untrusted(trusted_fixture=False)
    docker = shutil.which("docker")
    assert docker is not None

    candidate_path = Path(candidate_path).resolve()
    if not candidate_path.is_file():
        return {"ok": False, "isolation": status.mechanism, "error": f"missing candidate: {candidate_path}"}

    with _colima_visible_tempdir("evostrategy_policy_iso_") as tmp:
        work = Path(tmp)
        # Copy into workdir so container sees a fixed path without host tree exposure.
        code = candidate_path.read_text(encoding="utf-8")
        (work / "candidate.py").write_text(code, encoding="utf-8")

        cmd = [
            docker,
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--memory",
            mem_limit,
            "--cpus",
            cpus,
            "--pids-limit",
            "256",
            "--security-opt",
            "no-new-privileges",
            "--cap-drop",
            "ALL",
            "-e",
            "SDL_VIDEODRIVER=dummy",
            "-e",
            "PYGAME_HIDE_SUPPORT_PROMPT=1",
            "-v",
            f"{work}:/work:rw",
            "-w",
            "/work",
            image,
            "python",
            "/trusted/trusted_mpe2_eval.py",
            "--candidate",
            "/work/candidate.py",
            "--seeds",
            seeds,
            "--max-steps",
            str(max_steps),
            "--out",
            "/work/result.json",
        ]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout_s, check=False
            )
        except subprocess.TimeoutExpired as exc:
            return {
                "ok": False,
                "isolation": status.mechanism,
                "error": f"docker timeout after {timeout_s}s",
                "stdout": (exc.stdout or "")[-2000:] if isinstance(exc.stdout, str) else "",
                "stderr": (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else "",
            }

        result_path = work / "result.json"
        if not result_path.exists():
            return {
                "ok": False,
                "isolation": status.mechanism,
                "error": "no result.json from container",
                "stdout": (proc.stdout or "")[-2000:],
                "stderr": (proc.stderr or "")[-2000:],
                "returncode": proc.returncode,
            }
        data = json.loads(result_path.read_text(encoding="utf-8"))
        data["isolation"] = status.mechanism
        data["docker_returncode"] = proc.returncode
        data["image"] = image
        return data
