import builtins
import importlib
import json
import os
import resource
import sys
import time
import tracemalloc


def install_import_guard(allowed: set[str]) -> None:
    real_import = builtins.__import__
    real_import_module = importlib.import_module
    stdlib = sys.stdlib_module_names

    def check(name: str, caller_globals: dict) -> None:
        if caller_globals.get("__name__") == "__main__":
            top = name.split(".")[0]
            if top and top not in stdlib and top not in allowed:
                raise ImportError(f"Библиотека '{top}' не разрешена в этой лабораторной работе")

    def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0:
            check(name, globals if globals is not None else sys._getframe(1).f_globals)
        return real_import(name, globals, locals, fromlist, level)

    def guarded_import_module(name, package=None):
        if not name.startswith("."):
            check(name, sys._getframe(1).f_globals)
        return real_import_module(name, package)

    builtins.__import__ = guarded_import
    importlib.import_module = guarded_import_module


def main() -> None:
    path, mode, hard_mb, meta_fd, timeout = sys.argv[1:6]
    allowed = set(json.loads(sys.argv[6])) if len(sys.argv) > 6 else set()
    meta_fd = int(meta_fd)

    cap = int(hard_mb) * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))  # вывод и файлы не больше ~1 МБ

    for module in sorted(allowed):
        try:
            importlib.import_module(module)
        except Exception:
            pass  

    cpu = int(time.process_time()) + int(float(timeout)) + 3
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))

    meta = {"status": "ok", "error": None, "elapsed_sec": None, "peak_memory_mb": None}

    with open(path, encoding="utf-8") as f:
        source = f.read()
    sys.argv = ["student"]

    install_import_guard(allowed)

    try:
        code = compile(source, "<student>", "exec")   
        scope = {"__name__": "__main__", "__builtins__": builtins}
        if mode == "memory":
            tracemalloc.start()
        started = time.perf_counter()
        try:
            exec(code, scope)
        except SystemExit:
            pass
        finally:
            meta["elapsed_sec"] = round(time.perf_counter() - started, 3)
            if mode == "memory":
                meta["peak_memory_mb"] = tracemalloc.get_traced_memory()[1] / 1024 / 1024
                tracemalloc.stop()
    except MemoryError:
        meta["status"] = "memory_exceeded"
        meta["error"] = "MemoryError"
    except BaseException as e:  
        meta["status"] = "error"
        meta["error"] = str(e) or e.__class__.__name__

    try:
        sys.stdout.flush()
    except Exception:
        pass
    os.write(meta_fd, json.dumps(meta).encode("utf-8"))


if __name__ == "__main__":
    main()
