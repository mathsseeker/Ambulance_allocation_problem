# Person 4: benchmarking and experimental evaluation

Everything Person 4 builds lives in this folder. It only IMPORTS teammates' code:
Person 1's `Instance` / `evaluate` / `solve_robust` (`src/ambulance/`) and Person 2's
scorer, greedy and GRASP (`person2/`). Nothing outside `person4/` is changed.

| File | What it does | Status |
|---|---|---|
| `_paths.py` | Puts `src/`, `person2/`, `person4/` on the import path | done |
| `baselines.py` | `do_nothing` (stay put, forced moves to nearest open base) and `myopic_greedy` (coverage only, one ambulance at a time) | done (Phase 1) |
| `tests/test_baselines.py` | Hand-checked tiny-map cases + validity/determinism on 30 random instances, cross-checked with Person 1's `evaluate()` | 37/37 pass |
| `checks/check_baselines.py` | Sanity check vs Gurobi optimum on Person 2's 55 small instances | done |
| `exact.py` | `gurobi_exact` (wraps Person 1's `solve_robust`, proven lexicographic optimum) and `brute_force` (complete enumeration, no Gurobi) | done (Phase 2) |
| `tests/test_exact.py` | Brute force by hand, = naive enumeration (20), Gurobi = brute force (30), infeasible handling | pass |
| `checks/check_exact.py` | Gurobi on Person 3's 200 scenarios, Gurobi = brute force where enumerable, size probe -> `results/exact_*.csv` | done |

## Phase 2 findings (pip Gurobi licence, cloud Linux, Python 3.13)

- Person 3's 200 catalog scenarios: all OPTIMAL, median 0.03 s, max 0.16 s. Gurobi = brute force on all 80 enumerable ones.
- The licence (2000 vars/constrs) is NOT the binding limit, except Fez case 3: OPTIMAL up to |I| = 40 at T = 20 and |I| = 30 at T = 30,
  SIZE_LIMIT from about 34 (T = 30) / 50 (T = 20). Elsewhere base capacity runs out first (Edmonton ~24, Madrid ~35, Fez 1 ~33, Fez 2 ~41).
- Person 2's 8 'medium' instances solve to proven optimality in < 0.1 s; their best-known plans equal the optimum on all 8.

## Run

```bash
.venv/bin/python -m pytest person4/tests -v
.venv/bin/python person4/checks/check_baselines.py
```

## Phase 3: benchmark (`experiments/`)

| File | What it does |
|---|---|
| `experiments/run_benchmarks.py` | 460 instances (Person 3's 200 + 260 larger), 5 methods, one CSV row each. Resumable; `--retry-exact` re-runs only non-OPTIMAL Gurobi rows (after a licence upgrade); `--pilot` = 20-instance check |
| `experiments/summarize.py` | Scores every row against the proven optimum (or best known), first goal lost, coverage gap -> `results/benchmark_scored.csv`, `results/benchmark_summary.md` |
| `tests/test_benchmark_tools.py` | History slicing, priority-order scoring, reference choice, instance ids |

Full run: 6,283 s on a 4-core cloud Xeon (see `results/benchmark_runs_environment.json`). Final numbers should be re-run on the report machine.
Goal-4 values within 1e-5 count as equal (Gurobi's own numerical tolerance; see `summarize.py`).
