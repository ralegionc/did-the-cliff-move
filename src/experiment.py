"""Experiment driver. Stages (see PREREGISTRATION.md):

  python src/experiment.py smoke        # tiny instances, every solver, answers + models checked
  python src/experiment.py pilot        # ratio 4.26, seeds 100001-100010, sets N_A and N_B
  python src/experiment.py gridA N_A    # the ridge: 32 ratios x 50 instances at n = N_A
  python src/experiment.py gridB N_B    # scaling: 7 ratios x n = 50..N_B x 30 instances
  python src/experiment.py industrial   # SAT-Race 2006, 100 instances
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from runner import run_jobs  # noqa: E402
from solvers import SOLVERS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "data" / "results"
NAMES = [s.name for s in SOLVERS]

RATIOS_A = ([round(3.0 + 0.2 * i, 2) for i in range(4)]            # 3.0 3.2 3.4 3.6
            + [round(3.8 + 0.05 * i, 2) for i in range(21)]        # 3.80 .. 4.80
            + [round(5.0 + 0.2 * i, 2) for i in range(6)])         # 5.0 .. 6.0
RATIOS_A = sorted(set(RATIOS_A + [6.0]))
RATIOS_B = [3.5, 3.8, 4.0, 4.26, 4.6, 5.0, 6.0]


def rjob(exp, solver, n, ratio, seed):
    return {"key": f"{exp}|{solver}|{n}|{ratio}|{seed}", "exp": exp, "solver": solver,
            "n": n, "ratio": ratio, "seed": seed}


def main(argv):
    stage = argv[1]
    if stage == "smoke":
        jobs = [rjob("smoke", s, n, r, seed) for s in NAMES for n in (50, 100) for r in (3.5, 4.26, 5.5)
                for seed in range(1, 11)]
        run_jobs(jobs, RES / "smoke.jsonl", timeout=60, workers=7)
    elif stage == "pilot":
        # Step n up by 50 and stop once the slowest solver's median passes 30 s (enough to fix N_A and N_B).
        import pandas as pd
        for n in range(100, 1001, 50):
            jobs = [rjob("pilot", s, n, 4.26, seed) for s in NAMES for seed in range(100001, 100011)]
            run_jobs(jobs, RES / "pilot.jsonl", timeout=300, workers=7)
            d = pd.read_json(RES / "pilot.jsonl", lines=True)
            d = d[d["n"] == n]
            d["t"] = d["cpu"].where(d["status"] != "TIMEOUT", 300)
            worst = d.groupby("solver")["t"].median().max()
            print(f"n={n}: slowest median {worst:.2f} s", flush=True)
            if worst > 30:
                break
    elif stage == "gridA":
        n = int(argv[2])
        jobs = [rjob("A", s, n, r, seed) for s in NAMES for r in RATIOS_A for seed in range(1, 51)]
        run_jobs(jobs, RES / "gridA.jsonl", timeout=300, workers=7, shuffle_seed=1)
    elif stage == "gridB":
        nmax = int(argv[2])
        ns = list(range(50, nmax + 1, 25))  # Amendment 1: steps of 25
        jobs = [rjob("B", s, n, r, seed) for s in NAMES for r in RATIOS_B for n in ns for seed in range(1, 31)]
        run_jobs(jobs, RES / "gridB.jsonl", timeout=300, workers=7, shuffle_seed=2)
    elif stage == "industrial":
        inst = json.loads((ROOT / "data" / "industrial" / "instances.json").read_text())
        jobs = [{"key": f"I|{s}|{i['hash']}", "exp": "I", "solver": s, "hash": i["hash"],
                 "name": i["name"], "path": i["path"]} for s in NAMES for i in inst]
        run_jobs(jobs, RES / "industrial.jsonl", timeout=300, workers=6, kind="file", shuffle_seed=3)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
