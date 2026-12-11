"""Write docs/data.js for the interactive ridge (docs/index.html)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze import load  # noqa: E402
from solvers import SOLVERS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
a = load("gridA")
S = json.loads((ROOT / "results" / "summary.json").read_text())
ratios = sorted(a["ratio"].unique())
g = a.groupby(["solver", "ratio"])["t"]
med, q1, q3 = g.median(), g.quantile(0.25), g.quantile(0.75)
psat = (a[a["status"].isin(["SAT", "UNSAT"])].groupby(["ratio", "seed"])["status"].first().eq("SAT")
        .groupby("ratio").mean())
rows = []
for s in SOLVERS:
    pk = S["H1"]["peaks"][s.name]
    rows.append({"name": s.label, "year": s.year, "peak": round(pk["peak"], 3), "lo": round(pk["lo"], 3),
                 "hi": round(pk["hi"], 3),
                 "med": [round(float(med[s.name, r]), 4) for r in ratios],
                 "q1": [round(float(q1[s.name, r]), 4) for r in ratios],
                 "q3": [round(float(q3[s.name, r]), 4) for r in ratios]})
data = {"n": int(a["n"].iloc[0]), "ratios": [float(r) for r in ratios],
        "psat": [round(float(psat[r]), 3) for r in ratios], "rows": rows,
        "r50": round(S["K1"]["r50"], 3), "drift": round(S["H1"]["drift"], 3),
        "drift_ci": [round(x, 3) for x in S["H1"]["drift_ci"]]}
(ROOT / "docs" / "data.js").write_text("const DATA = " + json.dumps(data) + ";\n")
print("wrote docs/data.js")
