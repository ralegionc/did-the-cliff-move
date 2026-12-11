# Did the Cliff Move?

Random 3-SAT formulas are hardest near 4.26 clauses per variable, where they switch from almost always satisfiable to almost never. SAT solvers got enormously better between 2001 and 2024. I wanted to know whether that progress moved the hard spot, and whether solvers gained as much there as on the industrial problems they are tuned for.

I compiled ten solvers from 2001 to 2024 from source with one compiler and the same flags, ran them on one machine, and timed 38,600 random formulas plus the 100 instances of SAT-Race 2006. The hypotheses and pass rules were written down before any hard instance was timed ([PREREGISTRATION.md](PREREGISTRATION.md)).

**Short answer.** The cliff did not move: across 23 years the hardness peak drifted +0.009 clauses per variable (95% CI -0.043 to +0.043). But three of my other predictions missed. First, the peak was never at 4.26: every solver finds formulas hardest at 4.39 to 4.50, where most formulas are already unsatisfiable. Second, the exponential growth rate at the cliff did fall, by about half, with most of the fall arriving in 2005 with MiniSat 1.14. That 2005 solver is still the fastest of the ten at the cliff at every size from 175 to 300 variables but one.

Third, on industrial problems the same 23 years did buy more, just not ten times more: Kissat 4.0.1 is 4.6x faster than zChaff 2001 on SAT-Race 2006 and solves 90 of the 100 instances against zChaff's 37, while at the cliff it is only 1.6x faster. The ratio of the two speedups is 2.9, with a CI above 1.

![ridge](figures/01_ridge.png)

Interactive version (hover any cell for the times): [docs/index.html](docs/index.html).

## Scorecard

![scorecard](figures/06_scorecard.png)

| Check | Rule | Result | |
|---|---|---|---|
| K1 generator | 50% satisfiable point within 0.05 of 4.24 + 6.21/n = 4.271 | 4.263 | pass |
| K2 correctness | no disagreements, every model checks | 0 disagreements, 0 bad models, 0 answers against the benchmark's labels | pass |
| H1a peak location | every solver's peak in [4.10, 4.40] | 4.39 to 4.50 | **fail** |
| H1b peak drift | drift over 23.6 years within ±0.15 | +0.009 [-0.043, +0.043] | pass |
| H2 cliff vs industry | industrial speedup / cliff speedup ≥ 10, CI above 1 | 2.9 [1.5, 5.6] | **fail** |
| H3 growth rate | newest rate ≥ 0.75 × oldest | 0.47 | **fail** |

## The ten solvers

| Solver | Released | Lineage |
|---|---|---|
| zChaff 2001.2.17 | Feb 2001 | the first modern CDCL solver (watched literals, VSIDS) |
| MiniSat 1.14 | Jul 2005 | small, clean CDCL; clause minimisation |
| zChaff 2007.3.12 | Mar 2007 | last zChaff |
| MiniSat 2.2.0 | Jul 2010 | preprocessing, phase saving |
| Glucose 3.0 | Nov 2013 | learnt-clause quality (LBD) |
| CaDiCaL 1.0.0 | Jun 2019 | inprocessing |
| Kissat sc2020 | May 2020 | competition winner 2020 |
| Glucose 4.2.1 | May 2023 | last Glucose |
| Kissat 4.0.1 | Sep 2024 | family that won the 2024 competition |
| CaDiCaL 2.1.0 | Oct 2024 | current CaDiCaL |

All run at default settings. "Oldest" is zChaff 2001 and "newest" is Kissat 4.0.1, fixed in the pre-registration.

## Result 1: the cliff did not move, but it was never at 4.26

![easy-hard-easy](figures/02_easy_hard_easy.png)

At 200 variables, 50% of formulas are satisfiable at 4.263 clauses per variable, which matches the Crawford and Auton finite-size formula (K1). Every solver shows the same easy-hard-easy shape around it. But the fitted peak of median solve time sits to the right of that point for all ten solvers, between 4.39 (MiniSat 1.14, Glucose 3.0, CaDiCaL 2.1) and 4.50 (Kissat 4.0.1). At those ratios only 10 to 30% of formulas are satisfiable. For a CDCL solver the hardest formulas are the ones that are only just unsatisfiable: it has to prove that no assignment works, and near the threshold that proof is longest. I set the H1a band at [4.10, 4.40] around the textbook number, and the textbook number turned out to describe the satisfiability transition, not where these solvers struggle most.

The drift test is the one the pitch was about, and it passes with room to spare. Regressing peak on release year gives +0.009 clauses per variable over 23.6 years, with a bootstrap CI of ±0.043, a third of the ±0.15 band. The 2001 solver and the 2024 solvers struggle at the same place.

## Result 2: the growth rate fell, and 2005 did most of it

![scaling](figures/04_scaling.png)

At 4.26, every solver's median time grows exponentially with the number of variables: straight lines on a log scale from n = 100 to 300. The slopes, in doublings of solve time per 100 variables:

| Solver | Doublings per 100 vars | 95% CI |
|---|---|---|
| zChaff 2001 | 8.6 | 6.1 to 9.6 |
| MiniSat 1.14 | 6.1 | 5.5 to 6.4 |
| zChaff 2007 | 8.2 | 6.7 to 9.8 |
| MiniSat 2.2 | 7.0 | 6.4 to 7.6 |
| Glucose 3.0 | 6.6 | 5.9 to 7.0 |
| CaDiCaL 1.0 | 5.9 | 4.8 to 6.4 |
| Kissat sc2020 | 5.4 | 3.5 to 6.3 |
| Glucose 4.2.1 | 6.0 | 5.6 to 6.6 |
| Kissat 4.0.1 | 4.0 | 3.2 to 4.3 |
| CaDiCaL 2.1 | 5.9 | 5.1 to 6.4 |

H3 predicted that the newest solver would keep at least 75% of the oldest one's rate. It kept 47%, so H3 fails. Two things make that number less dramatic than it looks:

* **Kissat 4.0.1's rate is flattered by its start-up cost.** It takes about 0.1 s even on trivial formulas, so its small-n points sit high and its line is shallower. Fitting every solver over the same range changes the ratio: 0.54 for n = 200 to 275, about 0.58 for 175 to 275, and 0.74 for 225 to 300. Over the hardest range the newest solver keeps almost exactly the 75% I predicted. The pre-registered fit fails; the sensitivity analysis says the honest answer is "somewhere between a half and three quarters".
* **The drop is a step, not a trend.** MiniSat 1.14 (2005) cut the rate from 8.6 to 6.1 at once. The 19 years after it moved the rate between 5.4 and 7.0, with only Kissat 4 below that band.

## Result 3: the 2005 solver is still the fastest at the cliff

At ratio 4.26, MiniSat 1.14 has the lowest median time of all ten solvers at n = 175, 200, 250, 275 and 300 (Kissat sc2020 edges it at 225). Against Kissat 4.0.1, the geometric mean of its time over Kissat's is 0.31 to 0.81 for every n from 150 to 300. At 300 variables its median is 18.8 s against Kissat's 48.7 s. The largest formula each solver handles in a median of 10 s at 4.26:

| Solver | Largest n in 10 s |
|---|---|
| zChaff 2001 | 236 |
| zChaff 2007 | 248 |
| Glucose 3.0 | 261 |
| Glucose 4.2.1 | 265 |
| MiniSat 2.2 | 269 |
| CaDiCaL 2.1 | 271 |
| CaDiCaL 1.0 | 273 |
| Kissat sc2020 | 275 |
| Kissat 4.0.1 | 276 |
| **MiniSat 1.14** | **289** |

Twenty-three years moved the 10 s frontier from 236 to 276 variables, and a 2005 solver beats the 2024 ones. Modern solvers spend effort on preprocessing, inprocessing and clause-database management that pay off on structured problems, and on a uniformly random formula there is no structure for them to find.

![growth map](figures/05_growth_map.png)

Away from the cliff (exploratory), the same pattern holds: growth rates are highest at 4.26 and fall on both sides, and Kissat 4.0.1 has the lowest rate at every ratio from 4.0 up. Below the threshold (3.5 to 4.0) most solvers stay under 0.1 s up to n = 300, so those rates are mostly start-up noise.

## Result 4: industry versus the cliff

![speedup](figures/03_speedup_by_year.png)

H2 compares the newest solver's speedup over zChaff 2001 on the two kinds of problem, on the same machine:

* **At the cliff** (ratio 4.26, n = 200, 30 formulas): Kissat 4.0.1 is **1.6x** faster (geometric mean).
* **On SAT-Race 2006** (90 instances; 10 where both time out are left out): **4.6x** faster, and this is a lower bound, because zChaff 2001 fails on 53 of those 90 (47 timeouts, 6 stops at its 1 GB memory cap) and each failure counts as 300 s. The plainer number is the solved count: zChaff 2001 solves 37 of 100, Kissat 4.0.1 solves 90.

The ratio of the two speedups is 2.9 (bootstrap CI 1.5 to 5.6). Its CI lies above 1, so solvers did gain more on industrial problems than at the cliff, but H2 needed a ratio of at least 10 and fails.

The year-by-year lines show where the two diverged. In 2005 MiniSat 1.14 gained more at the cliff (3.2x) than on industrial problems (2.2x). From MiniSat 2.2 in 2010 onward, the industrial speedup jumps to 4 to 5.5x and stays there, while the cliff speedup sits between 1.4 and 2.7x. zChaff 2007 is slower than zChaff 2001 on these industrial instances (0.6x, 29 solved against 37). I have no explanation for that beyond noting that the 2007 code is a different engine, not a tuned 2001 one.

Two things probably keep the industrial number modest. SAT-Race 2006 was built for solvers of the MiniSat era, so most of its instances are now easy and the speedups after 2010 are capped by how much there is left to gain: the newest solvers solve 85 to 95 of the 100. And the 300 s limit hides the size of zChaff's failures. A harder, newer benchmark would likely show a bigger industrial gap, but that would no longer be a set the 2001 solver had any chance on.

## What I would not claim

* **This measures algorithms, not hardware.** Every solver ran on one 2022 laptop CPU (Ryzen 7 7735HS). A 2001 user on 2001 hardware saw far slower times; Fichte, Hecher and Szeider (2020) separate the two effects on industrial problems.
* **One n for the ridge.** Grid A is at n = 200 only, chosen by the pre-registered pilot rule. The peak position is known to shift slightly with n, so "4.39 to 4.50" is a statement about 200 variables.
* **Times below about 50 ms are coarse.** Windows counts process CPU time in 15.6 ms ticks, so the easy side of the curve is quantised.
* **Default settings only.** Several of these solvers have options for random instances; I did not tune any.
* **Amendment 1.** The pilot rule gave N_B = 200, which would have left H3 with about three usable points, so before any grid run I extended grid B to n = 300 in steps of 25. N_A = 200 was kept as the rule gave it.

## Things that went wrong along the way

* **zChaff 2001 gave wrong answers on industrial files.** It reads each line into a 4096-byte buffer and silently stops at the first longer line, so on several SAT-Race instances it parsed only part of the formula and answered SAT for formulas known to be UNSAT. The random formulas never have long lines, so grids A and B were unaffected. I raised the buffer to 1 MiB in [solvers/build.sh](solvers/build.sh), and [tests/test_core.py](tests/test_core.py) has a 2000-literal UNSAT formula that the unpatched build answers SAT and every patched solver answers UNSAT.
* **zChaff has a built-in 1 GB memory cap** ("MEM OUT"). On large industrial instances it stops there; those runs count as unsolved at 300 s, which can only understate how much newer solvers gained.
* **The first industrial run was ruined by sleep and by other load.** The PC slept part way through, after which new solver processes failed to start (Windows status 0xC0000142), and a later rerun overlapped another heavy job on the same machine, so wall-clock limits fired before solvers had used 300 s of CPU. I threw those runs away, changed the runner to limit CPU time rather than wall time (with a wall-clock backstop at 3x that marks a run as stalled, never as a timeout), and reran on an idle machine. That rerun was itself cut short by a Windows Update restart at 4 am; it resumed from where it stopped, after I dropped the runs the restart interrupted and any run whose wall time exceeded 1.3x its CPU time. In the final industrial data the median wall/CPU ratio is 1.02 (max 1.26), and every timeout used a full 300 s of CPU. Grid B ran with a median of 1.07 (max 1.41). Grid A's median is 1.15 (max 1.87): some other load shared the machine, which can inflate CPU time by a few percent through shared caches, but it was spread over all solvers by the shuffled job order and cannot move a peak location.

## Reproduce

Windows with [WinLibs GCC](https://winlibs.com/) on PATH and Git Bash, Python 3.11+.

```
bash solvers/fetch.sh            # downloads the exact solver sources
bash solvers/build.sh all        # builds solvers/bin/*.exe
python -m pytest tests
python src/experiment.py pilot
python src/experiment.py gridA 200
python src/experiment.py gridB 300
python src/fetch_industrial.py   # SAT-Race 2006 from the Global Benchmark Database
python src/experiment.py industrial
python src/analyze.py 200
python src/figures.py
python src/export_web.py
```

zChaff's licence does not allow redistributing its source, so the repo ships download and build scripts rather than solver code. Raw timings are in `data/results/*.jsonl`, one line per run.

## Files

* `solvers/` fetch and build scripts, Windows compatibility shims
* `src/gen.py` random 3-SAT generator and model checker
* `src/runner.py` timing harness (CPU time, one solver per core, Job Objects)
* `src/experiment.py` pilot, grids and industrial runs
* `src/analyze.py`, `src/figures.py` hypotheses and figures
* `results/summary.json` every number in this README
