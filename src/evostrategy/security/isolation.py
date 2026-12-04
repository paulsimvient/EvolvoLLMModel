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
    # Review-stage hold: Docker availability is not authorization. Do not
    # probe Docker or start a worker while the outstanding controls are open.
    raise IsolationUnavailableError(
        "Generated-code execution is disabled pending independent runtime-integrity review."
    )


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


class UntrustedActionSession:
    """Interactive Docker session that only serves select_action via JSON lines.

    Trusted evaluation must keep the environment and scoring outside this session.
    """

    def __init__(
        self,
        *,
        candidate_code: str,
        image: str = "evostrategy-phase01-untrusted:latest",
        mem_limit: str = "512m",
        cpus: str = "1.0",
        timeout_s: int = 120,
    ) -> None:
        self.candidate_code = candidate_code
        self.image = image
        self.mem_limit = mem_limit
        self.cpus = cpus
        self.timeout_s = timeout_s
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self._proc: subprocess.Popen | None = None
        self.status = require_isolation_for_untrusted(trusted_fixture=False)

    def __enter__(self) -> "UntrustedActionSession":
        require_isolation_for_untrusted(trusted_fixture=False)
        docker = shutil.which("docker")
        assert docker is not None
        self._tmpdir = _colima_visible_tempdir("evostrategy_act_")
        work = Path(self._tmpdir.name)
        (work / "candidate.py").write_text(self.candidate_code, encoding="utf-8")
        cmd = [
            docker,
            "run",
            "--rm",
            "-i",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--memory",
            self.mem_limit,
            "--cpus",
            self.cpus,
            "--pids-limit",
            "256",
            "--security-opt",
            "no-new-privileges",
            "--cap-drop",
            "ALL",
            "-v",
            f"{work}:/work:ro",
            "-w",
            "/work",
            self.image,
            "python",
            "-u",
            "/trusted/untrusted_action_worker.py",
        ]
        self._proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        ready = self._readline(timeout_s=30)
        if not ready.get("ok") or not ready.get("ready"):
            self.close()
            raise RuntimeError(f"untrusted worker failed to start: {ready}")
        return self

    def _readline(self, timeout_s: float | None = None) -> dict[str, Any]:
        assert self._proc is not None and self._proc.stdout is not None
        # Best-effort: rely on docker/process responsiveness; hard wall via caller.
        line = self._proc.stdout.readline()
        if not line:
            err = ""
            if self._proc.stderr is not None:
                err = self._proc.stderr.read()[-2000:]
            raise RuntimeError(f"untrusted worker closed stdout early: {err}")
        return json.loads(line)

    def act(
        self,
        *,
        observation: list[float],
        memory: dict[str, Any],
        available_actions: list[int],
        rng_seed: int,
    ) -> dict[str, Any]:
        assert self._proc is not None and self._proc.stdin is not None
        req = {
            "cmd": "act",
            "observation": observation,
            "memory": memory,
            "available_actions": available_actions,
            "rng_seed": int(rng_seed),
        }
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        return self._readline()

    def close(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.stdin and self._proc.poll() is None:
                    self._proc.stdin.write(json.dumps({"cmd": "shutdown"}) + "\n")
                    self._proc.stdin.flush()
            except Exception:
                pass
            try:
                self._proc.terminate()
            except Exception:
                pass
            try:
                self._proc.wait(timeout=5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def run_untrusted_policy_file_in_docker(
    *,
    candidate_path: Path | str,
    image: str = "evostrategy-phase01-untrusted:latest",
    seeds: str = "0,1,2",
    max_steps: int = 25,
    timeout_s: int = 180,
    mem_limit: str = "512m",
    cpus: str = "1.0",
) -> dict[str, Any]:
    """Evaluate untrusted policy with process-separated trust boundary.

    Untrusted: Docker action worker (select_action only).
    Trusted: host MPE2 env + scoring (never exec's candidate).
    """
    require_isolation_for_untrusted(trusted_fixture=False)
    # Import locally to avoid circular import at module load for lightweight gates.
    from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file

    seed_list = [int(s.strip()) for s in seeds.split(",") if s.strip()]
    try:
        return evaluate_candidate_file(
            candidate_path,
            seeds=seed_list,
            max_steps=max_steps,
            image=image,
        )
    except IsolationUnavailableError:
        raise
    except Exception as e:
        return {
            "ok": False,
            "isolation": "docker",
            "error": str(e),
            "trust_boundary": {
                "untrusted": "docker_action_worker_jsonl",
                "trusted": "host_mpe2_env_and_scoring",
                "candidate_exec_in_trusted_process": False,
            },
        }
