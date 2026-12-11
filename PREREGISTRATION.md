# Pre-registration: Did the Cliff Move?

Written 2026-12-06, before any solver was timed on a hard instance. The only runs before this file were smoke tests on two 60-variable instances to check that each binary answers correctly.

## Question

SAT solvers got far faster between 2001 and 2024. Random 3-SAT is hardest near 4.26 clauses per variable, where formulas switch from almost always satisfiable to almost never (the "cliff"). Did 25 years of solver progress move that hardness peak, and did solvers gain as much there as on industrial problems?

## Solvers

Ten releases of the CDCL lineage, each at its default settings, all compiled from source with the same compiler and flags (`solvers/build.sh`: GCC 16.2, `-O3 -DNDEBUG`, static):

| Solver | Release |
|---|---|
| zChaff 2001.2.17 | Feb 2001 |
| MiniSat 1.14 | Jul 2005 |
| zChaff 2007.3.12 | Mar 2007 |
| MiniSat 2.2.0 | Jul 2010 |
| Glucose 3.0 | Nov 2013 |
| CaDiCaL 1.0.0 | Jun 2019 |
| Kissat sc2020 | May 2020 |
| Glucose 4.2.1 | May 2023 |
| Kissat 4.0.1 | Sep 2024 |
| CaDiCaL 2.1.0 | Oct 2024 |

"Oldest" means zChaff 2001 and "newest" means Kissat 4.0.1, fixed now. Kissat 4.0.1 is the newest release of the winning solver family in the 2024 SAT Competition.

## Machine and timing

AMD Ryzen 7 7735HS (8 cores), Windows 11, one solver per physical core (each pinned to its own core, 7 at a time). Time is CPU time (user + kernel) of the solver process. Jobs are shuffled so every solver sees the same mix of heat, clock and background load. A run that hits the time limit counts as taking the time limit.

## Instances

Random 3-SAT in the fixed-clause-length model: each clause draws 3 distinct variables and negates each with probability 1/2. An instance is fixed by (n, ratio, seed), and every solver gets the same instances.

* **Grid A (the ridge):** n = N_A. Ratios 3.0 to 3.8 in steps of 0.2, 3.8 to 4.8 in steps of 0.05, and 5.0 to 6.0 in steps of 0.2 (31 ratios). 50 instances per ratio, seeds 1 to 50.
* **Grid B (scaling):** ratios 3.5, 3.8, 4.0, 4.26, 4.6, 5.0 and 6.0. n = 50, 100, 150, ... up to N_B. 30 instances per cell, seeds 1 to 30. Time limit 300 s.
* **Industrial set:** all 100 instances of SAT-Race 2006 (track `main_2006` in the Global Benchmark Database), a set built for solvers of the zChaff and MiniSat era. Time limit 300 s, 6 jobs at a time (these instances use more memory). Any instance that fails to download is dropped and listed.

**Pilot rule for N_A and N_B.** The pilot uses seeds 100001 to 100010 only, which are never reused. All ten solvers run at ratio 4.26 for n = 100, 150, 200, ... with a 300 s limit. N_A is the largest n (multiple of 50) where the slowest solver's pilot median is at most 10 s. N_B is the largest n where the slowest solver's median is at most 30 s. Grid A's time limit is 300 s.

## Known-answer checks (must pass before the hypotheses are read)

* **K1 (generator):** the fraction of satisfiable instances in grid A, fitted with a logistic curve in ratio, crosses 50% within 0.05 of Crawford and Auton's (1996) finite-size formula, 4.24 + 6.21/n.
* **K2 (correctness):** no two solvers disagree on any instance both solved, and every satisfying assignment a solver reports satisfies the formula. A solver that fails K2 is dropped and reported.

## Hypotheses and pass rules

**H1. The cliff did not move.**

* *Estimator:* for each solver on grid A, take the median CPU time at each ratio. Fit a quadratic to log10(median time) against ratio over the grid points within 0.3 of the slowest grid point. The peak is the vertex. A 95% CI comes from 1000 bootstrap resamples of the instances within each ratio.
* **H1a passes** if every solver's peak lies in [4.10, 4.40].
* **H1b passes** if the drift across the 23.6 years from oldest to newest release is within ±0.15 clauses per variable. Drift is the OLS slope of peak on release year, times 23.6, with its 95% bootstrap CI (resampling instances, refitting every peak and the slope).

**H2. Solvers gained much less at the cliff than on industrial problems.**

* *Speedup:* the geometric mean over instances of (oldest time / newest time), with timeouts counted at the time limit.
* *Random:* computed on grid B at ratio 4.26, n = N_A.
* *Industrial:* computed on the SAT-Race 2006 set, leaving out instances where both solvers time out. Because zChaff timeouts are counted at 300 s, this is a lower bound on the true industrial speedup.
* **H2 passes** if industrial speedup / random speedup ≥ 10, and the 95% bootstrap CI of that ratio lies above 1.

**H3. The exponential growth rate at the cliff barely changed.**

* *Fit:* for each solver, regress log2(median CPU time) on n at ratio 4.26 (grid B), using the n values where that solver's median is at least 0.05 s (above process start-up noise) and below the time limit. The slope b is in doublings per variable.
* **H3 passes** if b(newest) ≥ 0.75 × b(oldest). That means 23 years of progress cut the exponential rate by at most a quarter, and most of the gain is a constant factor.

## Exploratory (no prediction)

* Coarfa, Demopoulos and Vardi (CP 2000) found GRASP turning from polynomial to exponential growth near ratio 3.8, below the cliff. For each solver and ratio in grid B, compare an exponential fit (log time against n) with a polynomial fit (log time against log n), and report where growth turns exponential, and whether that moved with year.
* The "solver frontier": the largest n each solver handles in 10 s at 4.26, against year.
* Speedup against year for all ten solvers, random versus industrial.
* Whether the ridge gets sharper or wider with year.

## What would change the conclusions

* If K1 fails, the generator is wrong and nothing downstream is read.
* If the drift CI is wider than ±0.15 because of noise, H1b counts as failed (not shown), and I say so.
* Speedups depend on the hardware. This study runs every solver on one modern machine, so it measures algorithmic progress only, not hardware progress (Fichte, Hecher and Szeider 2020 separated the two).

## Amendment 1 (2026-12-07, after the pilot, before any grid A, grid B or industrial run)

Pilot medians at ratio 4.26 (10 seeds, CPU seconds, slowest solver): n = 100: 0.10, n = 150: 0.25, n = 200: 1.51, n = 250: 80.3 (zChaff 2001). Growth from 200 to 250 is far steeper than I assumed when writing the rule, so the rule gives **N_A = 200** and **N_B = 200**.

* N_A = 200 is kept as the rule says. Grid A runs at n = 200, and H2's random speedup is taken at n = 200 as written. The pilot already shows that ratio (about 6.5x on 10 seeds), so I do not move it.
* Grid B with N_B = 200 would leave H3 with about three usable n values, because the 0.05 s floor removes n = 50 and 100. Grid B is changed to **n = 50, 75, 100, ..., 300 (steps of 25)**, with 30 instances, the same seven ratios and the 300 s limit. Medians with timeouts counted at 300 s are used only while fewer than half the runs time out, which the H3 rule ("below the time limit") already implies.
* Nothing else changes: same solvers, estimators, pass rules and seeds.
