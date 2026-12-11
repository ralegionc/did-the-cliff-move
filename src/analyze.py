"""Pre-registered analysis (PREREGISTRATION.md). Writes results/summary.json and results/*.csv.

Everything here follows the pre-registered estimators; extra things are marked exploratory.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).parent))
from solvers import BY_NAME, NEWEST, OLDEST, SOLVERS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "data" / "results"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
T = 300.0
B = 1000
RNG = np.random.default_rng(20261206)
YEAR = {s.name: s.year for s in SOLVERS}
ORDER = [s.name for s in SOLVERS]


def load(name: str) -> pd.DataFrame:
    df = pd.read_json(RES / f"{name}.jsonl", lines=True)
    df = df[df["status"] != "WALLCAP"].copy()  # stalled runs (machine asleep) are rerun, never analysed
    unsolved = df["status"].isin(["TIMEOUT", "ERROR"])  # ERROR here = zChaff's built-in 1 GB "MEM OUT" abort
    if name == "industrial":
        inst = {i["hash"]: i for i in json.loads((ROOT / "data" / "industrial" / "instances.json").read_text())}
        df["truth"] = df["hash"].map(lambda h: inst[h]["result"])
        df["wrong"] = df["status"].isin(["SAT", "UNSAT"]) & df["truth"].isin(["sat", "unsat"]) & (df["status"].str.lower() != df["truth"])
        unsolved |= df["wrong"]
    df["unsolved"] = unsolved
    df["t"] = np.where(unsolved, T, df["cpu"]).astype(float)
    df["t"] = df["t"].clip(lower=1e-3)  # Windows reports CPU in 15.6 ms ticks; 0 means "under one tick"
    return df


# ---------------------------------------------------------------- checks
def k2_correctness(dfs: list[pd.DataFrame]) -> dict:
    out = {"model_failures": [], "disagreements": [], "errors": {}}
    for df in dfs:
        key = ["n", "ratio", "seed"] if "seed" in df else ["hash"]
        bad = df[(df["status"] == "SAT") & (df.get("model_ok") == False)]  # noqa: E712
        out["model_failures"] += bad[["solver"] + key].to_dict("records")
        solved = df[df["status"].isin(["SAT", "UNSAT"])]
        g = solved.groupby(key)["status"].nunique()
        for k in g[g > 1].index:
            out["disagreements"].append(str(k))
        if "wrong" in df:
            out.setdefault("wrong_vs_known_label", [])
            out["wrong_vs_known_label"] += df[df["wrong"]][["solver"] + key].to_dict("records")
        for s, c in df[df["status"] == "ERROR"].groupby("solver").size().items():
            out["errors"][s] = out["errors"].get(s, 0) + int(c)
    out["passed"] = not out["model_failures"] and not out["disagreements"] and not out.get("wrong_vs_known_label")
    return out


def logistic_50(ratios: np.ndarray, sat: np.ndarray) -> float:
    def nll(p):
        r50, k = p
        z = np.clip(k * (ratios - r50), -50, 50)
        q = 1 / (1 + np.exp(z))  # P(sat) falls with ratio
        q = np.clip(q, 1e-9, 1 - 1e-9)
        return -np.sum(sat * np.log(q) + (1 - sat) * np.log(1 - q))
    return float(minimize(nll, [4.26, 10.0], method="Nelder-Mead").x[0])


def k1_generator(a: pd.DataFrame, n: int) -> dict:
    ans = a[a["status"].isin(["SAT", "UNSAT"])].groupby(["ratio", "seed"])["status"].first().reset_index()
    r50 = logistic_50(ans["ratio"].to_numpy(), (ans["status"] == "SAT").to_numpy().astype(float))
    target = 4.24 + 6.21 / n
    psat = ans.groupby("ratio")["status"].apply(lambda s: (s == "SAT").mean())
    return {"r50": r50, "target": target, "diff": r50 - target, "passed": abs(r50 - target) <= 0.05,
            "n_with_answer": int(len(ans)), "psat": psat.round(3).to_dict()}


# ---------------------------------------------------------------- H1
def peak_of(ratios: np.ndarray, med: np.ndarray) -> tuple[float, bool]:
    """Vertex of a quadratic in log10(median) over grid points within 0.3 of the slowest point."""
    y = np.log10(med)
    i = int(np.argmax(y))
    m = np.abs(ratios - ratios[i]) <= 0.3 + 1e-9
    c2, c1, _ = np.polyfit(ratios[m], y[m], 2)
    if c2 >= 0:  # not a peak shape: fall back to the slowest grid point
        return float(ratios[i]), False
    v = -c1 / (2 * c2)
    return float(np.clip(v, ratios[m].min(), ratios[m].max())), True


def h1(a: pd.DataFrame) -> dict:
    ratios = np.array(sorted(a["ratio"].unique()))
    seeds = np.array(sorted(a["seed"].unique()))
    # tensor t[solver, ratio, seed]
    piv = a.pivot_table(index=["solver", "ratio"], columns="seed", values="t")
    tens = np.stack([piv.loc[s].reindex(ratios).to_numpy() for s in ORDER])
    years = np.array([YEAR[s] for s in ORDER])
    span = YEAR[NEWEST] - YEAR[OLDEST]

    def stats(tt):
        med = np.median(tt, axis=2)
        pk = np.array([peak_of(ratios, med[i])[0] for i in range(len(ORDER))])
        slope = np.polyfit(years, pk, 1)[0]
        return pk, slope * span, med

    pk, drift, med = stats(tens)
    boots_pk, boots_drift = [], []
    for _ in range(B):
        idx = RNG.integers(0, len(seeds), size=(len(ratios), len(seeds)))  # resample seeds per ratio, paired across solvers
        tt = np.take_along_axis(tens, idx[None, :, :].repeat(len(ORDER), 0), axis=2)
        p, d, _ = stats(tt)
        boots_pk.append(p)
        boots_drift.append(d)
    boots_pk, boots_drift = np.array(boots_pk), np.array(boots_drift)
    lo, hi = np.percentile(boots_pk, [2.5, 97.5], axis=0)
    dlo, dhi = np.percentile(boots_drift, [2.5, 97.5])
    peaks = {s: {"peak": pk[i], "lo": lo[i], "hi": hi[i], "quadratic_ok": peak_of(ratios, med[i])[1],
                 "peak_median_s": float(med[i].max())} for i, s in enumerate(ORDER)}
    pd.DataFrame(med, index=ORDER, columns=ratios).to_csv(OUT / "gridA_median_cpu.csv")
    return {"peaks": peaks, "drift": drift, "drift_ci": [dlo, dhi],
            "H1a_passed": bool(all(4.10 <= pk[i] <= 4.40 for i in range(len(ORDER)))),
            "H1b_passed": bool(dlo >= -0.15 and dhi <= 0.15)}


# ---------------------------------------------------------------- H2
def geo_speedup(t_old: np.ndarray, t_new: np.ndarray) -> float:
    return float(np.exp(np.mean(np.log(t_old / t_new))))


def speedups_random(b: pd.DataFrame, n: int, ratio: float = 4.26) -> pd.DataFrame:
    sub = b[(b["n"] == n) & (np.isclose(b["ratio"], ratio))]
    return sub.pivot_table(index="seed", columns="solver", values="t")


def speedups_industrial(ind: pd.DataFrame) -> pd.DataFrame:
    return ind.pivot_table(index="hash", columns="solver", values="t")


def h2(b: pd.DataFrame, ind: pd.DataFrame, n_a: int) -> dict:
    pr = speedups_random(b, n_a)
    pi = speedups_industrial(ind)
    pi_used = pi[~((pi[OLDEST] >= T) & (pi[NEWEST] >= T))]
    s_r = geo_speedup(pr[OLDEST].to_numpy(), pr[NEWEST].to_numpy())
    s_i = geo_speedup(pi_used[OLDEST].to_numpy(), pi_used[NEWEST].to_numpy())
    boots = []
    for _ in range(B):
        r = pr.sample(len(pr), replace=True, random_state=int(RNG.integers(1 << 31)))
        i = pi_used.sample(len(pi_used), replace=True, random_state=int(RNG.integers(1 << 31)))
        boots.append(geo_speedup(i[OLDEST].to_numpy(), i[NEWEST].to_numpy())
                     / geo_speedup(r[OLDEST].to_numpy(), r[NEWEST].to_numpy()))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    # exploratory: every solver against zChaff 2001
    per = {}
    for s in ORDER:
        pis = pi[~((pi[OLDEST] >= T) & (pi[s] >= T))]
        per[s] = {"year": YEAR[s], "random": geo_speedup(pr[OLDEST].to_numpy(), pr[s].to_numpy()),
                  "industrial": geo_speedup(pis[OLDEST].to_numpy(), pis[s].to_numpy()),
                  "industrial_solved": int((pi[s] < T).sum()), "random_median_s": float(pr[s].median())}
    return {"random_speedup": s_r, "industrial_speedup": s_i, "ratio": s_i / s_r, "ratio_ci": [lo, hi],
            "n_random": int(len(pr)), "n_industrial_used": int(len(pi_used)),
            "industrial_oldest_timeouts": int((pi_used[OLDEST] >= T).sum()),
            "H2_passed": bool(s_i / s_r >= 10 and lo > 1), "per_solver": per}


# ---------------------------------------------------------------- H3 and scaling
def growth_rate(sub: pd.DataFrame) -> tuple[float, list[int]]:
    """Slope of log2(median CPU) on n over the n where 0.05 s <= median < T."""
    med = sub.groupby("n")["t"].median()
    use = med[(med >= 0.05) & (med < T)]
    if len(use) < 3:
        return float("nan"), list(map(int, use.index))
    return float(np.polyfit(use.index.to_numpy(float), np.log2(use.to_numpy()), 1)[0]), list(map(int, use.index))


def boot_growth(sub: pd.DataFrame) -> list[float]:
    vals = []
    groups = {n: g for n, g in sub.groupby("n")}
    for _ in range(B):
        bs = pd.concat([g.sample(len(g), replace=True, random_state=int(RNG.integers(1 << 31))) for g in groups.values()])
        vals.append(growth_rate(bs)[0])
    return list(np.nanpercentile(vals, [2.5, 97.5]))


def h3(b: pd.DataFrame) -> dict:
    out = {}
    for s in ORDER:
        sub = b[(b["solver"] == s) & np.isclose(b["ratio"], 4.26)]
        g, ns = growth_rate(sub)
        out[s] = {"b": g, "ci": boot_growth(sub), "n_used": ns}
    bo, bn = out[OLDEST]["b"], out[NEWEST]["b"]
    return {"per_solver": out, "ratio_new_old": bn / bo, "H3_passed": bool(bn >= 0.75 * bo)}


def scaling_table(b: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: for every solver and ratio, exponential vs polynomial fit of median time against n."""
    rows = []
    for (s, r), sub in b.groupby(["solver", "ratio"]):
        med = sub.groupby("n")["t"].median()
        use = med[(med >= 0.05) & (med < T)]
        row = {"solver": s, "ratio": r, "year": YEAR[s], "n_points": len(use)}
        if len(use) >= 3:
            n = use.index.to_numpy(float)
            y = np.log2(use.to_numpy())
            pe = np.polyfit(n, y, 1)
            pp = np.polyfit(np.log2(n), y, 1)
            row.update(b_exp=pe[0], sse_exp=float(np.sum((np.polyval(pe, n) - y) ** 2)),
                       k_poly=pp[0], sse_poly=float(np.sum((np.polyval(pp, np.log2(n)) - y) ** 2)))
        rows.append(row)
    return pd.DataFrame(rows)


def frontier(b: pd.DataFrame, budget: float = 10.0) -> dict:
    """Exploratory: largest n whose median at 4.26 is under the budget, interpolated on log time."""
    out = {}
    for s in ORDER:
        med = b[(b["solver"] == s) & np.isclose(b["ratio"], 4.26)].groupby("n")["t"].median()
        n, y = med.index.to_numpy(float), np.log10(med.to_numpy())
        above = np.where(y > np.log10(budget))[0]
        if len(above) == 0:
            out[s] = {"n10s": float(n.max()), "censored": True}
        elif above[0] == 0:
            out[s] = {"n10s": float(n[0]), "censored": True}
        else:
            j = above[0]
            f = (np.log10(budget) - y[j - 1]) / (y[j] - y[j - 1])
            out[s] = {"n10s": float(n[j - 1] + f * (n[j] - n[j - 1])), "censored": False}
    return out


def exploratory_cliff(b: pd.DataFrame) -> dict:
    """Exploratory: growth rate on one common n range, and speedups at the cliff as n grows."""
    sub = b[np.isclose(b["ratio"], 4.26)]
    med = sub.groupby(["solver", "n"])["t"].median().unstack()
    common = {}
    for lo, hi in [(200, 275), (175, 275), (225, 300)]:
        row = {}
        for s in ORDER:
            m = med.loc[s]
            m = m[(m.index >= lo) & (m.index <= hi) & (m < T)]
            row[s] = float(np.polyfit(m.index.to_numpy(float), np.log2(m.to_numpy()), 1)[0]) if len(m) >= 3 else None
        common[f"{lo}-{hi}"] = row
    piv = sub.pivot_table(index=["n", "seed"], columns="solver", values="t")
    speed = {}
    for n in sorted(sub["n"].unique()):
        if n < 150:
            continue
        x = piv.loc[n]
        speed[int(n)] = {"zchaff2001_over_kissat4": geo_speedup(x[OLDEST].to_numpy(), x[NEWEST].to_numpy()),
                         "minisat114_over_kissat4": geo_speedup(x["minisat-1.14"].to_numpy(), x[NEWEST].to_numpy()),
                         "best_solver_by_median": str(x.median().idxmin())}
    return {"growth_common_range": common, "speedup_by_n": speed}


def main(n_a: int) -> None:
    summary = {}
    dfs = []
    if (RES / "gridA.jsonl").exists():
        a = load("gridA")
        dfs.append(a)
        summary["K1"] = k1_generator(a, n_a)
        summary["H1"] = h1(a)
    if (RES / "gridB.jsonl").exists():
        b = load("gridB")
        dfs.append(b)
        summary["H3"] = h3(b)
        st = scaling_table(b)
        st.to_csv(OUT / "scaling_fits.csv", index=False)
        summary["frontier_10s"] = frontier(b)
        summary["exploratory_cliff"] = exploratory_cliff(b)
        if (RES / "industrial.jsonl").exists():
            ind = load("industrial")
            dfs.append(ind)
            summary["H2"] = h2(b, ind, n_a)
    summary["K2"] = k2_correctness(dfs)
    # Contamination check: for solved runs over 1 s, wall/CPU near 1 means the solver had its core to itself.
    summary["wall_over_cpu"] = {}
    for nm, df in zip(["gridA", "gridB", "industrial"], dfs):
        x = df[df["status"].isin(["SAT", "UNSAT"]) & (df["cpu"] > 1)]
        q = (x["wall"] / x["cpu"]).quantile([0.5, 0.95, 0.99, 1.0])
        summary["wall_over_cpu"][nm] = {str(k): round(float(v), 3) for k, v in q.items()}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if "passed" in kk or kk in ("r50", "target", "drift", "drift_ci", "ratio", "ratio_ci", "ratio_new_old", "random_speedup", "industrial_speedup")}
                      for k, v in summary.items() if isinstance(v, dict) and k != "frontier_10s"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]))
