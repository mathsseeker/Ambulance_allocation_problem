"""Phase 4 sensitivity tests: how robust are the results to GRASP settings and to model parameters?

Two experiments on the SAME 15 medium instances (|I| = 16, 2 sleeping bases, seeds 0-2, one per
region/case: Madrid, Edmonton, Fez case 1, 2, 3; T = the smaller catalog value of each region).
Gurobi proves the optimum on all of them, so every heuristic run can be scored against a true optimum.

  A  "grasp"  GRASP settings. beta in {0, 0.1, 0.25, 0.5, 0.75, 1} x GRASP seeds 0-4
              (beta = 0 is deterministic, so only seed 0 is run). 100 iterations, 60 s cap,
              the benchmark's settings. Quality after 10 / 25 / 50 iterations is also stored.
  B  "model"  Model parameters, ONE AT A TIME around the default (T x1, q 0.3, alpha 0.97, M 2,
              capacity = default of the region):
                  T         x 0.5, 0.75, 1, 1.25, 1.5 of the region's base T (T2 = 2T moves with it)
                  q         0.1 .. 0.5   (chance that an ambulance is busy)
                  alpha     0.90, 0.95, 0.97, 0.99   (reliability of the 2T rule)
                  M         0 .. 4       (moves allowed before goal 3 counts "extra moves")
                  capacity  1 .. 4       (same capacity at every base, overrides the region's)
              Methods: gurobi (optimum), grasp (benchmark settings), p2_greedy, do_nothing.

The ambulance STATE (positions, shifts) depends only on (region, |I|, sleeping, seed), so a parameter
change never changes where the ambulances are; only the rules change.

RESUMABLE (rows already in the CSV are skipped). Runs jobs in parallel (one process per core), so
runtimes are a bit noisier than in the benchmark; use them for relative comparisons only.

Run from the repo folder:
    .venv/bin/python person4/experiments/run_sensitivity.py            # both parts (~45 min, 4 cores)
    .venv/bin/python person4/experiments/run_sensitivity.py --part grasp --quick   # 1 seed per region
Output: person4/results/sensitivity_runs.csv (+ _environment.json)
"""
import argparse
import csv
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # the person4 folder
import _paths  # noqa: E402,F401
sys.path.insert(0, str(_paths.REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from person3.official_instances import create_instance             # noqa: E402  (Person 3)
from ambulance.evaluate import evaluate                            # noqa: E402  (Person 1)
from scoring import goals, is_valid                                # noqa: E402  (Person 2)
from construction import greedy                                    # noqa: E402
from grasp import grasp                                            # noqa: E402
from baselines import do_nothing                                   # noqa: E402
from exact import gurobi_exact                                     # noqa: E402
from run_benchmarks import GRASP_SETTINGS, GUROBI_TIME_LIMIT, environment   # noqa: E402

RESULTS = _paths.REPO / "person4" / "results"
OUT = RESULTS / "sensitivity_runs.csv"
REGIONS = {   # label: (region, case, base T)
    "madrid": ("madrid", 1, 10), "edmonton": ("edmonton", 1, 8),
    "fez1": ("fez", 1, 20), "fez2": ("fez", 2, 20), "fez3": ("fez", 3, 20),
}
N_AMB, N_SLEEP, INST_SEEDS = 16, 2, (0, 1, 2)
BETAS, GRASP_SEEDS = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0), range(5)
DEFAULTS = dict(T_mult=1.0, q=0.3, alpha=0.97, M=2, capacity="default")
SWEEPS = {
    "T_mult": [0.5, 0.75, 1.0, 1.25, 1.5],
    "q": [0.1, 0.2, 0.3, 0.4, 0.5],
    "alpha": [0.90, 0.95, 0.97, 0.99],
    "M": [0, 1, 2, 3, 4],
    "capacity": [1, 2, 3, 4, "default"],
}
MODEL_METHODS = ["gurobi", "grasp", "p2_greedy", "do_nothing"]
FIELDS = ["part", "param", "value", "instance_id", "region_case", "inst_seed", "T", "q", "alpha", "M",
          "capacity", "method", "beta", "grasp_seed", "status", "proven_optimal", "runtime_s", "iterations",
          "valid", "f1", "f2", "f3", "f4", "f_at10", "f_at25", "f_at50", "forced_moves", "n_outside_V2",
          "message"]


def build(label, seed, T_mult=1.0, q=0.3, alpha=0.97, M=2, capacity="default"):
    region, case, T = REGIONS[label]
    cap = None if capacity == "default" else int(capacity)
    return create_instance(region, N_AMB, seed, n_sleeping=N_SLEEP, T=T * T_mult, case=case,
                           M=int(M), q=q, alpha=alpha, capacity=cap)


def best_at(history, n_iter, done):
    if done < n_iter:
        return None
    return json.dumps(list([g for (_, it, g) in history if it <= n_iter][-1]))


def jobs():
    """Each job = (key, part, param, value, label, inst_seed, params, method, beta, grasp_seed)."""
    out = []
    for label in REGIONS:
        for s in INST_SEEDS:
            out.append(("grasp", "-", "-", label, s, DEFAULTS, "gurobi", None, None))
            for beta in BETAS:
                for gs in (GRASP_SEEDS if beta > 0 else [0]):
                    out.append(("grasp", "beta", beta, label, s, DEFAULTS, "grasp", beta, gs))
            for param, values in SWEEPS.items():
                for v in values:
                    if v == DEFAULTS[param] and param != "T_mult":
                        continue          # the default setting is stored once, under T_mult = 1
                    p = {**DEFAULTS, param: v}
                    for m in MODEL_METHODS:
                        out.append(("model", param, v, label, s, p, m, None, None))
    return out


def job_key(j):
    part, param, value, label, s, _, m, beta, gs = j
    return (part, param, str(value), f"{label}_seed{s}", m, str(beta), str(gs))


def row_key(r):
    n = lambda x: "None" if x in ("", None) else str(x)
    return (r["part"], r["param"], n(r["value"]), r["instance_id"], r["method"], n(r["beta"]), n(r["grasp_seed"]))


def run_job(j):
    part, param, value, label, s, p, method, beta, gs = j
    inst = build(label, s, **p)
    row = {"part": part, "param": param, "value": value, "instance_id": f"{label}_seed{s}",
           "region_case": label, "inst_seed": s, "T": inst.T, "q": inst.q, "alpha": inst.alpha, "M": inst.M,
           "capacity": p["capacity"], "method": method, "beta": beta, "grasp_seed": gs,
           "forced_moves": inst.forced_moves, "n_outside_V2": inst.n_outside_V2, "proven_optimal": False}
    if not inst.robust_guaranteed_feasible():
        row.update(status="INFEASIBLE", message="capacity condition fails (Model R has no valid plan)")
        return row
    t0 = time.perf_counter()
    if method == "gurobi":
        r = gurobi_exact(inst, GUROBI_TIME_LIMIT)
        row.update(status=r["status"], proven_optimal=r["proven_optimal"], runtime_s=r["runtime"],
                   message=r["message"])
        plan = r["plan"]
    elif method == "grasp":
        settings = {**GRASP_SETTINGS}
        if beta is not None:
            settings.update(beta=beta, seed=gs)
        r = grasp(inst, **settings)
        plan = r["plan"]
        row.update(status="DONE", runtime_s=r["runtime"], iterations=r["iterations"],
                   **{f"f_at{n}": best_at(r["history"], n, r["iterations"]) for n in (10, 25, 50)})
    else:
        plan = {"p2_greedy": greedy, "do_nothing": do_nothing}[method](inst)
        row.update(status="DONE", runtime_s=time.perf_counter() - t0)
    if plan is not None:
        row["valid"] = bool(is_valid(inst, plan) and evaluate(inst, plan, "robust")["feasible"])
        row.update(dict(zip(("f1", "f2", "f3", "f4"), goals(inst, plan))))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["grasp", "model", "all"], default="all")
    ap.add_argument("--quick", action="store_true", help="instance seed 0 only (smoke test)")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    env = {**environment(), "workers": args.workers, "note": "jobs run in parallel, one per worker"}
    (RESULTS / "sensitivity_runs_environment.json").write_text(json.dumps(env, indent=2))

    rows = list(csv.DictReader(open(OUT, newline=""))) if OUT.exists() else []
    done = {row_key(r) for r in rows}
    todo = [j for j in jobs() if (args.part == "all" or j[0] == args.part)
            and (not args.quick or j[4] == 0) and job_key(j) not in done]
    todo.sort(key=lambda j: j[3] != "fez3")            # slowest instances first: better load balance
    print(f"{len(todo)} jobs to run on {args.workers} workers", flush=True)
    t0 = time.perf_counter()
    with Pool(args.workers) as pool:
        for n, row in enumerate(pool.imap_unordered(run_job, todo), 1):
            rows.append({k: row.get(k) for k in FIELDS})
            if n % 20 == 0 or n == len(todo):
                tmp = OUT.with_suffix(".tmp")
                with open(tmp, "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    w.writeheader()
                    w.writerows(rows)
                os.replace(tmp, OUT)
                print(f"[{n}/{len(todo)}] {time.perf_counter() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
