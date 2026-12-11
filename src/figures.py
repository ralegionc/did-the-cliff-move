"""Figures. Dark poster style; solvers are ordered by release year and coloured on one
sequential ramp (older = darker blue, newer = brighter), always with direct labels."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from analyze import T, load  # noqa: E402
from solvers import NEWEST, OLDEST, SOLVERS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)
OUT = ROOT / "results"

BG, PANEL, INK, INK2, GRID = "#0f1115", "#15181e", "#e8e8e8", "#9c9c9c", "#2a2e36"
ACCENT = "#f47230"  # orange: the one highlight (theory line / industrial series)
RAMP = ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#519ced", "#6aabf1", "#84b9f3", "#9dc8f7", "#b6d5f8", "#cce3fd"]
HEAT = LinearSegmentedColormap.from_list("ridge", ["#0f1115", "#0e3d7e", "#1b64be", "#338ced", "#84b9f3", "#cce3fd", "#ffffff"])
LABEL = {s.name: s.label for s in SOLVERS}
ORDER = [s.name for s in SOLVERS]
COL = {s: RAMP[i] for i, s in enumerate(ORDER)}
HL = {"zchaff-2001.2.17": "#e76624", "minisat-1.14": "#00a888", "kissat-4.0.1": "#338ced"}  # highlighted three
MUTED = "#4a4f59"

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": PANEL, "savefig.facecolor": BG,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "grid.color": GRID, "font.family": "DejaVu Sans", "font.size": 11,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def summary() -> dict:
    return json.loads((OUT / "summary.json").read_text())


def fig_ridge(a: pd.DataFrame, S: dict) -> None:
    med = a.groupby(["solver", "ratio"])["t"].median().unstack()
    med = med.loc[ORDER]
    ratios = med.columns.to_numpy(float)
    rel = med.div(med.max(axis=1), axis=0)
    edges = np.concatenate([[ratios[0] - 0.1], (ratios[1:] + ratios[:-1]) / 2, [ratios[-1] + 0.1]])
    fig = plt.figure(figsize=(14, 7.6))
    ax = fig.add_axes([0.17, 0.14, 0.62, 0.68])
    axr = fig.add_axes([0.81, 0.14, 0.15, 0.68], sharey=ax)
    y = np.arange(len(ORDER) + 1) - 0.5
    pc = ax.pcolormesh(edges, y, rel.to_numpy(), cmap=HEAT, norm=LogNorm(vmin=5e-3, vmax=1), shading="flat")
    pk = S["H1"]["peaks"]
    for i, s in enumerate(ORDER):
        ax.plot([pk[s]["lo"], pk[s]["hi"]], [i, i], color=BG, lw=5, solid_capstyle="round")
        ax.plot([pk[s]["lo"], pk[s]["hi"]], [i, i], color=INK, lw=1.6, solid_capstyle="round")
        ax.plot(pk[s]["peak"], i, "o", ms=8, mfc=INK, mec=BG, mew=2)
    ax.axvline(4.267, color=ACCENT, lw=1.4, ls=(0, (4, 3)))
    ax.text(4.267, -0.85, "4.267, the theoretical threshold", color=ACCENT, ha="center", va="bottom", fontsize=10)
    ax.set_yticks(range(len(ORDER)))
    ax.set_yticklabels([LABEL[s] for s in ORDER], color=INK)
    ax.set_ylim(len(ORDER) - 0.5, -1.2)
    ax.set_xlabel("clauses per variable")
    ax.set_xlim(edges[0], edges[-1])
    for sp in ax.spines.values():
        sp.set_visible(False)
    cax = fig.add_axes([0.17, 0.06, 0.25, 0.018])
    cb = fig.colorbar(pc, cax=cax, orientation="horizontal")
    cb.set_label("median solve time, as a share of that solver's own worst ratio", color=INK2, fontsize=9)
    cb.outline.set_visible(False)
    # right: how hard the peak is in absolute terms
    peak_s = med.max(axis=1)
    axr.barh(range(len(ORDER)), peak_s.to_numpy(), color=[COL[s] for s in ORDER], height=0.62)
    axr.set_xscale("log")
    for i, v in enumerate(peak_s):
        axr.text(v * 1.15, i, f"{v:.2g} s" if v < 100 else f"{v:.0f} s", va="center", fontsize=9, color=INK)
    axr.set_title("time at the peak", fontsize=10, color=INK2, loc="left", fontweight="normal")
    axr.tick_params(labelleft=False, left=False)
    axr.set_xlim(peak_s.min() / 2, peak_s.max() * 8)
    for sp in axr.spines.values():
        sp.set_visible(False)
    axr.grid(axis="x", lw=0.5)
    n = int(a["n"].iloc[0])
    d = S["H1"]["drift"]
    lo, hi = S["H1"]["drift_ci"]
    fig.text(0.02, 0.95, "Did the cliff move?", fontsize=24, fontweight="bold", color=INK)
    fig.text(0.02, 0.905, f"Random 3-SAT, n = {n} variables, 50 formulas per column. Each row is one solver release, oldest at the top. "
             f"Dots: fitted hardness peak with 95% CI.", fontsize=11, color=INK2)
    r50 = S["K1"]["r50"]
    pks = [v["peak"] for v in pk.values()]
    fig.text(0.02, 0.875, f"Peak drift from 2001 to 2024: {d:+.3f} clauses per variable (95% CI {lo:+.3f} to {hi:+.3f}). "
             f"Every peak sits right of the 50%-satisfiable point ({r50:.2f}), at {min(pks):.2f} to {max(pks):.2f}.",
             fontsize=11, color=INK2)
    fig.savefig(FIG / "01_ridge.png", dpi=160)
    plt.close(fig)


def fig_absolute(a: pd.DataFrame) -> None:
    med = a.groupby(["solver", "ratio"])["t"].median().unstack().loc[ORDER]
    psat = a[a["status"].isin(["SAT", "UNSAT"])].groupby(["ratio", "seed"])["status"].first().eq("SAT").groupby("ratio").mean()
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw={"height_ratios": [3, 1.1], "hspace": 0.08})
    for s in ORDER:
        if s not in HL:
            ax.plot(med.columns, med.loc[s], color=MUTED, lw=1.3)
    for s, c in HL.items():
        ax.plot(med.columns, med.loc[s], color=c, lw=2.4)
        i = int(np.argmax(med.loc[s].to_numpy()))
        ax.annotate(LABEL[s], (med.columns[i], med.loc[s].iloc[i]), textcoords="offset points", xytext=(8, 6), fontsize=10, color=INK)
    ax.axhspan(1e-3, 0.05, color=BG, alpha=0.55, lw=0)
    ax.text(5.98, 0.038, "below 50 ms: Windows times in 15.6 ms ticks", fontsize=8.5, color=INK2, ha="right")
    ax.set_yscale("log")
    ax.set_ylim(0.012, 5)
    ax.set_ylabel("median CPU seconds, n = 200 (50 formulas)")
    ax.grid(lw=0.5)
    ax.axvline(4.267, color=ACCENT, lw=1.2, ls=(0, (4, 3)))
    ax.set_title("Same easy-hard-easy shape for every solver, 2001 to 2024 (7 others in grey)", pad=10)
    ax2.plot(psat.index, psat.to_numpy(), color=INK, lw=2)
    ax2.axvline(4.267, color=ACCENT, lw=1.2, ls=(0, (4, 3)))
    ax2.axhline(0.5, color=GRID, lw=1)
    ax2.set_ylabel("share satisfiable")
    ax2.set_xlabel("clauses per variable")
    ax2.grid(lw=0.5)
    for a_ in (ax, ax2):
        for sp in a_.spines.values():
            sp.set_visible(False)
    ax.set_xlim(3.0, 6.0)
    fig.subplots_adjust(left=0.1, right=0.97, top=0.92, bottom=0.08)
    fig.savefig(FIG / "02_easy_hard_easy.png", dpi=160)
    plt.close(fig)


def fig_speedup(S: dict) -> None:
    per = S["H2"]["per_solver"]
    yrs = np.array([per[s]["year"] for s in ORDER])
    r = np.array([per[s]["random"] for s in ORDER])
    i = np.array([per[s]["industrial"] for s in ORDER])
    solved = np.array([per[s]["industrial_solved"] for s in ORDER])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.62})
    ax.plot(yrs, i, "-o", color=ACCENT, lw=2.2, ms=8, mec=PANEL, mew=2)
    ax.plot(yrs, r, "-o", color="#338ced", lw=2.2, ms=8, mec=PANEL, mew=2)
    ax.text(2025.3, i[-2:].mean(), "industrial\n(SAT-Race 2006)", color=INK, va="center", fontsize=10)
    ax.text(2025.3, r[-2:].mean(), "random 3-SAT\nat the cliff", color=INK, va="center", fontsize=10)
    for k, dy in ((1, 14), (2, -18), (3, 12)):
        y = r[k] if k == 1 else i[k]
        ax.annotate(LABEL[ORDER[k]], (yrs[k], y), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=9, color=INK2)
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 3, 5, 8])
    ax.set_yticklabels(["0.5x", "1x", "2x", "3x", "5x", "8x"])
    ax.minorticks_off()
    ax.set_ylim(0.45, 9)
    ax.axhline(1, color=INK2, lw=1, ls=":")
    ax.set_xlim(2000, 2029.5)
    ax.set_ylabel("speedup over zChaff 2001 (geometric mean, same machine)")
    ax.set_title(f"Industrial problems got {S['H2']['industrial_speedup']:.1f}x faster; the cliff got {S['H2']['random_speedup']:.1f}x", pad=10)
    ax.grid(lw=0.5)
    ax2.barh(range(len(ORDER)), solved, color=[HL.get(s, "#5b6170") for s in ORDER], height=0.65)
    for k, v in enumerate(solved):
        ax2.text(v + 1, k, str(v), va="center", fontsize=9.5, color=INK)
    ax2.set_yticks(range(len(ORDER)))
    ax2.set_yticklabels([f"{LABEL[s]} ({int(per[s]['year'])})" for s in ORDER])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 108)
    ax2.set_xlabel("SAT-Race 2006 instances solved in 300 s (of 100)")
    ax2.set_title("Solved within the limit", pad=10)
    ax2.grid(lw=0.5, axis="x")
    for a_ in (ax, ax2):
        for sp in a_.spines.values():
            sp.set_visible(False)
    fig.text(0.01, 0.015, "Industrial speedups are lower bounds: zChaff 2001 runs stopped at 300 s count as 300 s.", color=INK2, fontsize=9)
    fig.subplots_adjust(left=0.06, right=0.97, top=0.9, bottom=0.12)
    fig.savefig(FIG / "03_speedup_by_year.png", dpi=160)
    plt.close(fig)


def fig_scaling(b: pd.DataFrame, S: dict) -> None:
    sub = b[np.isclose(b["ratio"], 4.26) & (b["n"] >= 100)]
    med = sub.groupby(["solver", "n"])["t"].median().unstack().loc[ORDER]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 6.4), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.25})
    for s in ORDER:
        if s not in HL:
            ax.plot(med.columns, med.loc[s], color=MUTED, lw=1.4)
    for s, c in HL.items():
        m = med.loc[s]
        ax.plot(m.index, m, "-o", color=c, lw=2.4, ms=6, mec=PANEL, mew=1.5)
        ax.text(m.index[-1] + 5, m.iloc[-1], LABEL[s], fontsize=10, va="center", color=INK)
    ax.text(305, med.drop(list(HL)).iloc[:, -1].max() * 1.7, "7 others (grey)", fontsize=10, va="center", color=INK2)
    ax.set_yscale("log")
    ax.axhline(T, color=GRID, lw=1, ls=":")
    ax.text(102, T * 1.15, "300 s limit (zChaff medians at n = 300 are timeouts)", fontsize=8.5, color=INK2)
    ax.set_xlabel("variables (n), ratio 4.26")
    ax.set_ylabel("median CPU seconds (30 formulas)")
    ax.set_title("Exponential at every age; the 2005 solver is still the fastest", pad=10)
    ax.grid(lw=0.5)
    ax.set_xlim(95, 345)
    per = S["H3"]["per_solver"]
    yrs = {x.name: x.year for x in SOLVERS}
    for s in ORDER:
        c = HL.get(s, "#8a909c")
        lo, hi = per[s]["ci"][0] * 100, per[s]["ci"][1] * 100
        ax2.plot([yrs[s], yrs[s]], [lo, hi], color=c, lw=2)
        ax2.plot(yrs[s], per[s]["b"] * 100, "o", color=c, ms=9, mec=PANEL, mew=2)
    for s in HL:
        right = s != NEWEST
        ax2.annotate(LABEL[s], (yrs[s], per[s]["b"] * 100), textcoords="offset points", xytext=(10 if right else -10, -3),
                     ha="left" if right else "right", fontsize=9.5, color=INK)
    thr = 0.75 * per[OLDEST]["b"] * 100
    ax2.axhline(thr, color=INK2, lw=1, ls=(0, (4, 3)))
    ax2.text(2000.3, thr + 0.2, "H3 pass line: 0.75 x zChaff 2001", fontsize=8.5, color=INK2)
    ax2.set_xlabel("release year")
    ax2.set_ylabel("doublings of solve time per 100 variables")
    ax2.set_title("Growth rate at the cliff (95% CI)", pad=10)
    ax2.grid(lw=0.5)
    ax2.set_ylim(0, 11)
    ax2.set_xlim(2000, 2028)
    for a_ in (ax, ax2):
        for sp in a_.spines.values():
            sp.set_visible(False)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.9, bottom=0.11)
    fig.savefig(FIG / "04_scaling.png", dpi=160)
    plt.close(fig)


def fig_growth_map(b: pd.DataFrame) -> None:
    st = pd.read_csv(OUT / "scaling_fits.csv")
    piv = st.pivot_table(index="solver", columns="ratio", values="b_exp").reindex(ORDER) * 100
    fig, ax = plt.subplots(figsize=(10, 6.4))
    im = ax.imshow(piv.to_numpy(), cmap=HEAT, aspect="auto", vmin=0)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.iat[i, j]
            if np.isfinite(v):
                ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=9, color=BG if v > 0.6 * np.nanmax(piv.to_numpy()) else INK)
            else:
                ax.text(j, i, "easy", ha="center", va="center", fontsize=8, color=INK2)
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels([f"{c:g}" for c in piv.columns])
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels([LABEL[s] for s in ORDER], color=INK)
    ax.set_xlabel("clauses per variable")
    ax.set_title("Doublings of median solve time per 100 variables (exploratory)", pad=10)
    cb = fig.colorbar(im, ax=ax, fraction=0.04)
    cb.outline.set_visible(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "05_growth_map.png", dpi=160)
    plt.close(fig)


def fig_scorecard(S: dict) -> None:
    rows = []
    k1 = S["K1"]
    rows.append(("K1 generator: 50% satisfiable point", f"{k1['target']:.3f} +/- 0.05", f"{k1['r50']:.3f}", k1["passed"]))
    k2 = S["K2"]
    rows.append(("K2 answers agree, models check", "0 failures", f"{len(k2['disagreements'])} disagreements, {len(k2['model_failures'])} bad models", k2["passed"]))
    pk = S["H1"]["peaks"]
    lo = min(v["peak"] for v in pk.values())
    hi = max(v["peak"] for v in pk.values())
    rows.append(("H1a every peak in [4.10, 4.40]", "all 10", f"{lo:.2f} to {hi:.2f}", S["H1"]["H1a_passed"]))
    d0, d1 = S["H1"]["drift_ci"]
    rows.append(("H1b 2001-2024 drift within +/-0.15", "CI inside +/-0.15", f"{S['H1']['drift']:+.3f} ({d0:+.3f} to {d1:+.3f})", S["H1"]["H1b_passed"]))
    h2 = S["H2"]
    rows.append(("H2 industrial gain / cliff gain >= 10", ">= 10, CI > 1", f"{h2['ratio']:.1f} ({h2['ratio_ci'][0]:.1f} to {h2['ratio_ci'][1]:.1f})", h2["H2_passed"]))
    h3 = S["H3"]
    rows.append(("H3 growth rate: newest >= 0.75 x oldest", ">= 0.75", f"{h3['ratio_new_old']:.2f}", h3["H3_passed"]))
    fig, ax = plt.subplots(figsize=(12, 0.62 * len(rows) + 1.2))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(len(rows) + 0.4, -0.9)
    for x, h in zip((0.0, 0.42, 0.62, 0.9), ("Test", "Pass rule", "Result", "Verdict")):
        ax.text(x, -0.4, h, color=INK2, fontsize=10, fontweight="bold")
    for i, (name, rule, res, ok) in enumerate(rows):
        ax.text(0.0, i + 0.3, name, color=INK, fontsize=11)
        ax.text(0.42, i + 0.3, rule, color=INK2, fontsize=10.5)
        ax.text(0.62, i + 0.3, res, color=INK, fontsize=10.5)
        ax.text(0.9, i + 0.3, ("✓ passed" if ok else "✗ failed"), color=("#0aac23" if ok else "#eb6263"), fontsize=11, fontweight="bold")
        ax.axhline(i + 0.75, color=GRID, lw=0.8)
    fig.savefig(FIG / "06_scorecard.png", dpi=160, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


def main() -> None:
    S = summary()
    a = load("gridA")
    fig_ridge(a, S)
    fig_absolute(a)
    if "H3" in S:
        b = load("gridB")
        fig_scaling(b, S)
        fig_growth_map(b)
    if "H2" in S:
        fig_speedup(S)
        fig_scorecard(S)


if __name__ == "__main__":
    main()
