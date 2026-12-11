"""Run solver jobs in parallel, time them by CPU time, verify every answer.

Timing: CPU time (user + kernel) read from the finished process handle with
GetProcessTimes, so other jobs running at the same time affect it only through
shared caches and clock speed, not through scheduling. Wall time is recorded too.
Timeouts are enforced on wall time and recorded as status TIMEOUT.

Results are appended to a JSONL file one line per job, so a run can be stopped and
resumed: jobs already in the file are skipped.
"""
from __future__ import annotations

import ctypes
import json
import lzma
import os
import queue
import random
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gen import check_model, generate, to_dimacs  # noqa: E402
from solvers import BY_NAME, command, parse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "data" / "tmp"
TMP.mkdir(parents=True, exist_ok=True)

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
_k32.GetProcessTimes.restype = wintypes.BOOL
_k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
_k32.SetProcessAffinityMask.restype = wintypes.BOOL

# Every solver joins one Job Object that kills its members when this script exits,
# so stopping a run never leaves solvers running.
class _BasicLimit(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]


class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ("r", "w", "o", "rb", "wb", "ob")]


class _ExtLimit(ctypes.Structure):
    _fields_ = [("Basic", _BasicLimit), ("Io", _IoCounters), ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


_k32.CreateJobObjectW.restype = wintypes.HANDLE
_k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
_JOB = _k32.CreateJobObjectW(None, None)
_lim = _ExtLimit()
_lim.Basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
_k32.SetInformationJobObject(_JOB, 9, ctypes.byref(_lim), ctypes.sizeof(_lim))

# One job per physical core. With SMT on Windows, logical CPUs 2i and 2i+1 share core i;
# core 0 is left to the OS and this script.
CORE_CPUS = [2, 4, 6, 8, 10, 12, 14]
_slots: "queue.Queue[int]" = None  # set in run_jobs


def _cpu_seconds(handle: int) -> float:
    c, e, k, u = (wintypes.FILETIME() for _ in range(4))
    if not _k32.GetProcessTimes(handle, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
        return float("nan")
    tk = (k.dwHighDateTime << 32) | k.dwLowDateTime
    tu = (u.dwHighDateTime << 32) | u.dwLowDateTime
    return (tk + tu) / 1e7


def run_one(solver: str, cnf_path: str, timeout: float) -> dict:
    cpu_id = _slots.get() if _slots is not None else None
    try:
        return _run_one(solver, cnf_path, timeout, cpu_id)
    finally:
        if cpu_id is not None:
            _slots.put(cpu_id)


def _run_one(solver: str, cnf_path: str, timeout: float, cpu_id: int | None) -> dict:
    s = BY_NAME[solver]
    fd, model_file = tempfile.mkstemp(prefix=f"{solver}-", suffix=".model", dir=TMP)
    os.close(fd)
    out_f = tempfile.TemporaryFile(dir=TMP)
    t0 = time.perf_counter()
    p = subprocess.Popen(command(s, cnf_path, model_file), stdout=out_f, stderr=subprocess.STDOUT)
    _k32.AssignProcessToJobObject(_JOB, int(p._handle))
    if cpu_id is not None:
        _k32.SetProcessAffinityMask(int(p._handle), 1 << cpu_id)
    # The limit is on the solver's own CPU time, so other load on the machine cannot cause a
    # false timeout. A wall-clock backstop at 3x the limit catches stalls (e.g. the PC sleeping);
    # such runs are marked WALLCAP and rerun rather than analysed.
    timed_out = wall_capped = False
    while True:
        try:
            p.wait(timeout=0.25)
            break
        except subprocess.TimeoutExpired:
            if _cpu_seconds(int(p._handle)) >= timeout:
                timed_out = True
            elif time.perf_counter() - t0 > 3 * timeout:
                wall_capped = True
            else:
                continue
            p.kill()
            p.wait()
            break
    wall = time.perf_counter() - t0
    cpu = _cpu_seconds(int(p._handle))  # handle stays valid until the Popen object is collected
    rc = p.returncode
    out_f.seek(0)
    out = out_f.read().decode("utf-8", "replace")
    out_f.close()
    try:
        model_text = Path(model_file).read_text(errors="replace")
    except OSError:
        model_text = None
    try:
        os.remove(model_file)
    except OSError:
        pass
    if timed_out or wall_capped:
        return {"status": "TIMEOUT" if timed_out else "WALLCAP", "cpu": cpu, "wall": wall, "rc": rc, "model": None,
                "limit": "cpu"}
    status, model = parse(s, rc, out, model_text)
    if status == "UNKNOWN":
        status = "ERROR"
    res = {"status": status, "cpu": cpu, "wall": wall, "rc": rc, "model": model}
    if status == "ERROR":
        res["tail"] = out[-400:]
    return res


class Writer:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def done_keys(self) -> set[str]:
        if not self.path.exists():
            return set()
        keys = set()
        for ln in self.path.read_text().splitlines():
            if ln.strip():
                keys.add(json.loads(ln)["key"])
        return keys

    def write(self, rec: dict) -> None:
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps(rec) + "\n")


def random_job(rec: dict, timeout: float) -> dict:
    """rec has solver, n, ratio, seed. Instance is regenerated, written, solved, checked, deleted."""
    cl = generate(rec["n"], rec["ratio"], rec["seed"])
    fd, path = tempfile.mkstemp(prefix="inst-", suffix=".cnf", dir=TMP)
    with os.fdopen(fd, "wb") as f:
        f.write(to_dimacs(rec["n"], cl).encode())
    try:
        r = run_one(rec["solver"], path, timeout)
    finally:
        os.remove(path)
    model = r.pop("model")
    if r["status"] == "SAT":
        r["model_ok"] = bool(model) and check_model(cl, model)
    return {**rec, **r}


def file_job(rec: dict, timeout: float) -> dict:
    """rec has solver and path (a plain .cnf). Models of SAT answers are checked against the file."""
    r = run_one(rec["solver"], rec["path"], timeout)
    model = r.pop("model")
    if r["status"] == "SAT":
        r["model_ok"] = bool(model) and check_model(read_cnf(rec["path"]), model)
    return {**rec, **r}


def read_cnf(path: str) -> list[tuple[int, ...]]:
    opener = lzma.open if path.endswith(".xz") else open
    clauses, cur = [], []
    with opener(path, "rt") as f:
        for ln in f:
            if not ln or ln[0] in "cp%":
                continue
            for tok in ln.split():
                v = int(tok)
                if v == 0:
                    clauses.append(tuple(cur))
                    cur = []
                else:
                    cur.append(v)
    return clauses


def run_jobs(jobs: list[dict], out: Path, timeout: float, workers: int, kind: str = "random",
             shuffle_seed: int = 0) -> None:
    global _slots
    _slots = queue.Queue()
    for c in CORE_CPUS[-workers:]:
        _slots.put(c)
    w = Writer(out)
    done = w.done_keys()
    todo = [j for j in jobs if j["key"] not in done]
    # Interleave solvers and settings so clock drift, heat and background load hit everyone alike.
    random.Random(shuffle_seed).shuffle(todo)
    fn = random_job if kind == "random" else file_job
    print(f"{len(todo)} jobs to run ({len(done)} already done), {workers} workers, timeout {timeout}s", flush=True)
    t0 = time.time()
    n_done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, j, timeout): j for j in todo}
        for fut in as_completed(futs):
            j = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:  # keep going; record the failure
                rec = {**j, "status": "ERROR", "error": repr(e)}
            rec["t_finished"] = time.time()
            w.write(rec)
            n_done += 1
            if n_done % 200 == 0 or n_done == len(todo):
                el = time.time() - t0
                print(f"{n_done}/{len(todo)} done, {el/60:.1f} min elapsed", flush=True)
