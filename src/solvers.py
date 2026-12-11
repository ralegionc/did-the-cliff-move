"""The ten solvers: 25 years of the CDCL lineage, all built with identical flags by solvers/build.sh.

year = release date of the exact version (decimal year), from the release tag / archive dates.
Every solver runs with its default settings; the only extra arguments ask it to write a model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "solvers" / "bin"


@dataclass(frozen=True)
class Solver:
    name: str
    label: str
    year: float
    family: str
    style: str  # how to call it and read the answer

    @property
    def exe(self) -> str:
        return str(BIN / f"{self.name}.exe")


SOLVERS = [
    Solver("zchaff-2001.2.17", "zChaff 2001", 2001.13, "zChaff", "zchaff"),
    Solver("minisat-1.14", "MiniSat 1.14", 2005.50, "MiniSat", "minisat114"),
    Solver("zchaff-2007.3.12", "zChaff 2007", 2007.19, "zChaff", "zchaff"),
    Solver("minisat-2.2.0", "MiniSat 2.2", 2010.52, "MiniSat", "minisat"),
    Solver("glucose-3.0", "Glucose 3.0", 2013.86, "Glucose", "minisat"),
    Solver("cadical-1.0.0", "CaDiCaL 1.0", 2019.45, "CaDiCaL", "dimacs"),
    Solver("kissat-sc2020", "Kissat sc2020", 2020.40, "Kissat", "dimacs"),
    Solver("glucose-4.2.1", "Glucose 4.2.1", 2023.35, "Glucose", "minisat"),
    Solver("kissat-4.0.1", "Kissat 4.0.1", 2024.70, "Kissat", "dimacs"),
    Solver("cadical-2.1.0", "CaDiCaL 2.1", 2024.77, "CaDiCaL", "dimacs"),
]
BY_NAME = {s.name: s for s in SOLVERS}
OLDEST, NEWEST = "zchaff-2001.2.17", "kissat-4.0.1"


def command(s: Solver, cnf: str, model_file: str) -> list[str]:
    if s.style == "zchaff":
        return [s.exe, cnf]
    if s.style in ("minisat", "minisat114"):
        return [s.exe, cnf, model_file]
    return [s.exe, "-q", cnf]  # CaDiCaL / Kissat print s/v lines


_INT = re.compile(r"-?\d+")


def parse(s: Solver, rc: int, out: str, model_text: str | None) -> tuple[str, dict[int, bool] | None]:
    """Return (status in {SAT, UNSAT, UNKNOWN}, model or None)."""
    status, lits = "UNKNOWN", []
    if s.style == "zchaff":
        # 2007 prints "RESULT:<tab>SAT"; 2001 prints "RESULT:<tab><file> SAT RunTime: ..."
        m = re.search(r"RESULT:[^\n]*?\s(UNSAT|SAT)(?:\s|$)", out, re.M)
        if m and m.group(1) == "UNSAT":
            status = "UNSAT"
        elif m:
            status = "SAT"
            lines = out.splitlines()
            for i, ln in enumerate(lines):
                if "instance satisfiable" in ln.lower() and i + 1 < len(lines):
                    lits = [int(x) for x in _INT.findall(lines[i + 1].split("Random")[0])]
                    break
    elif s.style in ("minisat", "minisat114"):
        if rc == 10:
            status = "SAT"
        elif rc == 20:
            status = "UNSAT"
        if status == "SAT" and model_text:
            # MiniSat writes "SAT" then the model; Glucose writes the model alone.
            body = model_text.split("\n", 1)[1] if model_text.startswith("SAT") else model_text
            lits = [int(x) for x in _INT.findall(body)]
    else:
        if re.search(r"^s UNSATISFIABLE", out, re.M):
            status = "UNSAT"
        elif re.search(r"^s SATISFIABLE", out, re.M):
            status = "SAT"
            for ln in out.splitlines():
                if ln.startswith("v "):
                    lits.extend(int(x) for x in _INT.findall(ln[2:]))
    model = {abs(l): l > 0 for l in lits if l != 0} if status == "SAT" else None
    return status, model
