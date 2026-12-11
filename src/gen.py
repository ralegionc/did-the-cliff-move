"""Random k-SAT generator (fixed clause-length model).

Each clause picks k distinct variables uniformly at random and negates each with
probability 1/2. This is the standard model behind the 4.267 threshold for k=3.
Instances are fully determined by (k, n, ratio, seed), so they are regenerated on
demand instead of stored.
"""
from __future__ import annotations

import random
from pathlib import Path


def n_clauses(n: int, ratio: float) -> int:
    return int(round(ratio * n))


def generate(n: int, ratio: float, seed: int, k: int = 3) -> list[tuple[int, ...]]:
    rng = random.Random(f"{k}-{n}-{ratio:.3f}-{seed}")
    m = n_clauses(n, ratio)
    clauses = []
    for _ in range(m):
        vs = rng.sample(range(1, n + 1), k)
        clauses.append(tuple(v if rng.random() < 0.5 else -v for v in vs))
    return clauses


def to_dimacs(n: int, clauses: list[tuple[int, ...]], comment: str = "") -> str:
    lines = []
    if comment:
        lines.append(f"c {comment}")
    lines.append(f"p cnf {n} {len(clauses)}")
    lines.extend(" ".join(map(str, c)) + " 0" for c in clauses)
    return "\n".join(lines) + "\n"


def write_instance(path: Path, n: int, ratio: float, seed: int, k: int = 3) -> list[tuple[int, ...]]:
    cl = generate(n, ratio, seed, k)
    path.write_bytes(to_dimacs(n, cl, f"random {k}-SAT n={n} ratio={ratio:.3f} seed={seed}").encode())
    return cl


def check_model(clauses, model: dict[int, bool]) -> bool:
    """True if every clause has a literal made true by the model (unassigned vars count as false-ish: fail)."""
    for c in clauses:
        if not any((lit > 0) == model.get(abs(lit), lit < 0) for lit in c if abs(lit) in model):
            return False
    return True
