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

## Run

```bash
.venv/bin/python -m pytest person4/tests -v
.venv/bin/python person4/checks/check_baselines.py
```
