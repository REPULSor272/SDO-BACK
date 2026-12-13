import json
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile

HARD_MEMORY_MB = int(os.getenv("SANDBOX_HARD_MEMORY_MB", "768"))
MAX_TIMEOUT_SEC = float(os.getenv("SANDBOX_MAX_TIMEOUT_SEC", "30"))
STARTUP_GRACE_SEC = 1.0
MAX_OUTPUT_BYTES = 200_000
HERE = os.path.dirname(os.path.abspath(__file__))
CHILD = os.path.join(HERE, "child.py")
MANIFEST = os.path.join(HERE, "libs.json")


def load_manifest() -> list[dict]:
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def imports_for(allowed_libs: list[str]) -> list[str]:
    wanted = {name.strip().lower().replace("_", "-") for name in allowed_libs}
    modules: set[str] = set()
    for item in load_manifest():
        if item["name"] in wanted:
            modules.update(item["imports"])
    return sorted(modules)


def _run_child(code_path: str, workdir: str, tag: str, mode: str, stdin_text: str, timeout: float,
               allowed_imports: list[str]) -> dict:
    out_path = os.path.join(workdir, f"stdout_{tag}_{mode}.txt")
    r, w = os.pipe()
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }
    stdin_bytes = stdin_text.encode("utf-8")
    if stdin_bytes and not stdin_bytes.endswith(b"\n"):
        stdin_bytes += b"\n"

    timed_out = False
    try:
        with open(out_path, "wb") as out:
            proc = subprocess.Popen(
                [sys.executable, "-I", CHILD, code_path, mode, str(HARD_MEMORY_MB), str(w), str(timeout),
                 json.dumps(allowed_imports)],
                stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL,
                env=env, cwd=workdir, pass_fds=(w,), start_new_session=True,
            )
            os.close(w)
            w = None
            try:
                grace = STARTUP_GRACE_SEC + 1.5 * len(allowed_imports)
                proc.communicate(stdin_bytes, timeout=timeout + min(grace, 15.0))
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
        meta = None
        if not timed_out and select.select([r], [], [], 1)[0]:
            try:
                meta = json.loads(os.read(r, 65536).decode("utf-8"))
            except ValueError:
                meta = None
    finally:
        if w is not None:
            os.close(w)
        os.close(r)

    with open(out_path, "rb") as f:
        stdout = f.read(MAX_OUTPUT_BYTES).decode("utf-8", errors="replace")
    return {"timed_out": timed_out, "stdout": stdout, "meta": meta}


def _execute_one(code_path: str, workdir: str, tag: str, stdin_text: str,
                 timeout: float, memory_mb: float | None, allowed_imports: list[str]) -> dict:
    first = _run_child(code_path, workdir, tag, "time", stdin_text, timeout, allowed_imports)
    if first["timed_out"]:
        return {"status": "timeout", "stdout": first["stdout"], "error": None,
                "elapsed_sec": None, "peak_memory_mb": None}
    meta = first["meta"]
    if meta is None:
        return {"status": "error", "stdout": first["stdout"], "error": "Программа завершилась аварийно",
                "elapsed_sec": None, "peak_memory_mb": None}
    result = {"status": meta["status"], "stdout": first["stdout"], "error": meta["error"],
              "elapsed_sec": meta["elapsed_sec"], "peak_memory_mb": None}
    if result["status"] != "ok" or memory_mb is None:
        return result

    second_timeout = min(MAX_TIMEOUT_SEC, timeout * 20 + 2)
    second = _run_child(code_path, workdir, tag, "memory", stdin_text, second_timeout, allowed_imports)
    mem = second["meta"]
    if second["timed_out"] or mem is None or mem.get("peak_memory_mb") is None:
        return result                      # измерить не удалось: студента не штрафуем
    result["peak_memory_mb"] = round(mem["peak_memory_mb"], 4)
    if mem["status"] == "memory_exceeded" or result["peak_memory_mb"] > memory_mb:
        result["status"] = "memory_exceeded"
    return result


def main() -> None:
    if "--manifest" in sys.argv:
        sys.stdout.write(json.dumps(load_manifest(), ensure_ascii=False))
        return

    req = json.load(sys.stdin)
    timeout = min(float(req.get("timeout_sec") or 5), MAX_TIMEOUT_SEC)
    memory_mb = req.get("memory_mb")
    allowed_imports = imports_for(req.get("allowed_libs") or [])

    workdir = tempfile.mkdtemp(prefix="run_", dir="/tmp")
    try:
        code_path = os.path.join(workdir, "student.py")
        with open(code_path, "w", encoding="utf-8") as f:
            f.write(req["code"])

        results = []
        for index, stdin_text in enumerate(req["inputs"]):
            res = _execute_one(code_path, workdir, str(index), stdin_text, timeout, memory_mb, allowed_imports)
            results.append(res)
            if res["status"] != "ok":
                break
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    sys.stdout.write(json.dumps({"results": results}))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
