import asyncio
import json
import os
import subprocess
import time
import uuid
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

IMAGE = os.getenv("SANDBOX_IMAGE", "sdo-python-sandbox:latest")
MAX_CONCURRENT = int(os.getenv("RUNNER_MAX_CONCURRENT", "4"))
MAX_TIMEOUT_SEC = float(os.getenv("RUNNER_MAX_TIMEOUT_SEC", "30"))
MAX_TOTAL_SEC = float(os.getenv("RUNNER_MAX_TOTAL_SEC", "120"))
STARTUP_SEC = float(os.getenv("RUNNER_STARTUP_SEC", "15"))     
CONTAINER_MEMORY = os.getenv("SANDBOX_MEMORY", "1g")
CONTAINER_CPUS = os.getenv("SANDBOX_CPUS", "1")
CONTAINER_PIDS = os.getenv("SANDBOX_PIDS", "64")
LABEL = "sdo=student-run"

app = FastAPI(title="python-runner")
_slots = asyncio.Semaphore(MAX_CONCURRENT)


class RunRequest(BaseModel):
    code: str = Field(max_length=200_000)
    inputs: list[Annotated[str, StringConstraints(max_length=100_000)]] = Field(min_length=1, max_length=200)
    timeout_sec: float = Field(5, gt=0)
    memory_mb: float | None = Field(None, gt=0)
    allowed_libs: list[Annotated[str, StringConstraints(max_length=100)]] = Field(default_factory=list, max_length=50)


class TestRun(BaseModel):
    status: str                       
    stdout: str = ""
    error: str | None = None
    elapsed_sec: float | None = None
    peak_memory_mb: float | None = None


class RunResponse(BaseModel):
    results: list[TestRun]


def _docker(*args: str, timeout: float = 20) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, timeout=timeout)


def _kill(name: str) -> None:
    for args in (("kill", name), ("rm", "-f", name)):
        try:
            _docker(*args, timeout=15)
        except Exception:
            pass


def _docker_run_cmd(name: str, *sandbox_args: str) -> list[str]:
    """Команда запуска одноразового контейнера со всеми ограничениями."""
    return [
        "docker", "run", "--rm", "-i", "--init",
        "--name", name, "--label", LABEL,
        "--network", "none",                       
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777",
        "--user", "10001:10001",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", CONTAINER_MEMORY, "--memory-swap", CONTAINER_MEMORY,
        "--cpus", CONTAINER_CPUS,
        "--pids-limit", CONTAINER_PIDS,
        "--ulimit", "nofile=256:256",
        IMAGE,
        *sandbox_args,
    ]


def _launch(req: RunRequest, timeout: float) -> RunResponse:
    payload = json.dumps({
        "code": req.code,
        "inputs": req.inputs,
        "timeout_sec": timeout,
        "memory_mb": req.memory_mb,
        "allowed_libs": req.allowed_libs,
    }).encode("utf-8")

    
    lib_cost = 2.0 * len(req.allowed_libs)         
    per_test = (timeout + 1) * (22 if req.memory_mb is not None else 1) + lib_cost * (2 if req.memory_mb is not None else 1)
    total_timeout = min(MAX_TOTAL_SEC, len(req.inputs) * per_test + STARTUP_SEC)

    name = f"sdo-run-{uuid.uuid4().hex[:12]}"
    cmd = _docker_run_cmd(name)

    try:
        proc = subprocess.run(cmd, input=payload, capture_output=True, timeout=total_timeout)
    except subprocess.TimeoutExpired:
        _kill(name)
        return RunResponse(results=[TestRun(status="timeout")])

    if proc.returncode == 137:                     
        return RunResponse(results=[TestRun(status="memory_exceeded")])
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace")[-300:] or f"docker rc={proc.returncode}")

    try:
        lines = proc.stdout.decode("utf-8", errors="replace").strip().splitlines()
        data = json.loads(lines[-1])
        return RunResponse(results=data["results"])
    except (ValueError, KeyError, IndexError):
        return RunResponse(results=[TestRun(status="error", error="Программа завершилась аварийно")])


@app.on_event("startup")
def cleanup_orphans() -> None:
    try:
        ids = _docker("ps", "-aq", "--filter", f"label={LABEL}").stdout.decode().split()
        if ids:
            _docker("rm", "-f", *ids)
    except Exception:
        pass


@app.post("/run", response_model=RunResponse)
async def run(req: RunRequest) -> RunResponse:
    timeout = min(req.timeout_sec, MAX_TIMEOUT_SEC)
    async with _slots:
        try:
            return await asyncio.to_thread(_launch, req, timeout)
        except Exception as e:  
            raise HTTPException(status_code=502, detail=f"sandbox unavailable: {e}")


_catalog_cache: tuple[float, list] = (0.0, [])
CATALOG_TTL_SEC = 20


def _load_catalog() -> list:
    global _catalog_cache
    cached_at, cached = _catalog_cache
    if cached and time.time() - cached_at < CATALOG_TTL_SEC:
        return cached
    name = f"sdo-run-{uuid.uuid4().hex[:12]}"
    proc = subprocess.run(_docker_run_cmd(name, "--manifest"), capture_output=True, timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace")[-300:] or f"docker rc={proc.returncode}")
    catalog = json.loads(proc.stdout.decode("utf-8"))
    _catalog_cache = (time.time(), catalog)
    return catalog


@app.get("/libs")
async def libs() -> list:
    try:
        return await asyncio.to_thread(_load_catalog)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"sandbox unavailable: {e}")


@app.get("/health")
async def health() -> dict:
    try:
        ok = (await asyncio.to_thread(_docker, "image", "inspect", IMAGE, timeout=10)).returncode == 0
    except Exception:
        ok = False
    return {"status": "ok", "sandbox_image": ok}
