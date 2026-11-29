"""Phase 3 benchmark runner: every method on the SAME instances, one CSV row per (instance, method).

Instances (all built with Person 3's generator, person3/official_instances.py):
  catalog   Person 3's 200 official scenarios (|I| in {4, 8})
  extended  larger fleets, |I| = 12 .. capacity limit of each region, the catalog's two T values,
            2 sleeping bases, seeds 0-4 (Fez case 3 up to |I| = 60, beyond the free Gurobi licence)

Methods: do_nothing, myopic_greedy (Person 4), p2_greedy (Person 2's greedy = GRASP beta 0),
         grasp (Person 2, beta 0.25, seed 0, 100 iterations, 60 s cap), gurobi (Person 1's Model R, 60 s cap).
For GRASP the quality after 10 and 50 iterations is also stored (from its improvement history:
the first N iterations of a run are exactly an N-iteration run with the same seed).

Raw results only (goals, runtime, status, validity). Gaps are computed by summarize.py, so they
update automatically when Gurobi rows are re-run.

RESUMABLE: rows already in the CSV are skipped. After a Gurobi licence upgrade:
    .venv/bin/python person4/experiments/run_benchmarks.py --retry-exact
re-runs only the Gurobi rows that are not OPTIMAL (SIZE_LIMIT / TIME_LIMIT) and replaces them.

Run from the repo folder:
    .venv/bin/python person4/experiments/run_benchmarks.py --pilot      # ~20 instances, quick check
    .venv/bin/python person4/experiments/run_benchmarks.py              # everything
    .venv/bin/python person4/experiments/summarize.py
"""
import argparse
import csv
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # the person4 folder
import _paths  # noqa: E402,F401
sys.path.insert(0, str(_paths.REPO))

from person3.catalog import instance_from_row, read_catalog        # noqa: E402  (Person 3)
from person3.official_instances import create_instance             # noqa: E402
from ambulance.evaluate import evaluate                            # noqa: E402  (Person 1)
from scoring import goals, is_valid                                # noqa: E402  (Person 2)
from construction import greedy                                    # noqa: E402
from grasp import grasp                                            # noqa: E402
from baselines import do_nothing, myopic_greedy                    # noqa: E402
from exact import gurobi_exact                                     # noqa: E402

RESULTS = _paths.REPO / "person4" / "results"
GRASP_SETTINGS = dict(beta=0.25, iterations=100, time_limit=60.0, seed=0, mode="first")
GUROBI_TIME_LIMIT = 60.0
EXTENDED = {   # label: (region, case, two T values, fleet sizes)
    "madrid": ("madrid", 1, (10, 15), [12, 16, 20, 24, 30]),
    "edmonton": ("edmonton", 1, (8, 12), [12, 16, 20, 24]),
    "fez1": ("fez", 1, (20, 30), [12, 16, 20, 24, 30]),
    "fez2": ("fez", 2, (20, 30), [12, 16, 20, 30, 40]),
    "fez3": ("fez", 3, (20, 30), [12, 16, 20, 30, 40, 50, 60]),
}
EXT_SEEDS = range(5)
METHODS = ["do_nothing", "myopic_greedy", "p2_greedy", "grasp", "gurobi"]
FIELDS = ["instance_id", "source", "region", "case", "n_ambulances", "n_bases", "n_areas", "T",
          "n_sleeping", "seed", "method", "status", "proven_optimal", "runtime_s", "iterations",
          "valid", "f1", "f2", "f3", "f4", "f_at10", "f_at50", "n_vars", "n_constrs", "message"]


def instance_specs():
    """Yield (instance_id, source, region, case, builder) in a fixed order."""
    for _, row in read_catalog().iterrows():
        yield (row["scenario_id"], "catalog", row["region"], int(row["case"]),
               (lambda row=row: instance_from_row(row)))
    for label, (region, case, Ts, sizes) in EXTENDED.items():
        for nI in sizes:
            for T in Ts:
                for seed in EXT_SEEDS:
                    iid = f"ext_{label}_I{nI}_T{T}_S2_seed{seed}"
                    yield iid, "extended", region, case, (lambda r=region, n=nI, s=seed, t=T, c=case:
                                            create_instance(r, n, s, n_sleeping=2, T=t, case=c))


def pilot_specs():
    """A quick subset: 2 catalog scenarios per region/case and the smallest + largest extended sizes."""
    specs, seen = [], {}
    for spec in instance_specs():
        iid, source = spec[0], spec[1]
        if source == "catalog":
            group = iid.split("_I")[0]
            if seen.get(group, 0) < 2:
                seen[group] = seen.get(group, 0) + 1
                specs.append(spec)
        elif iid.endswith("seed0") and ("_T20_" in iid or "_T10_" in iid or "_T8_" in iid):
            label, nI = iid.split("_")[1], int(iid.split("_I")[1].split("_")[0])
            if nI in (EXTENDED[label][3][0], EXTENDED[label][3][-1]):
                specs.append(spec)
    return specs


def goals_cols(inst, plan):
    f1, f2, f3, f4 = goals(inst, plan)
    return {"f1": f1, "f2": f2, "f3": f3, "f4": f4}


def best_at(history, n_iter, done):
    """Goals of the best plan within the first n_iter iterations (None if the run did fewer)."""
    if done < n_iter:
        return None
    best = [g for (_, it, g) in history if it <= n_iter][-1]
    return json.dumps([best[0], best[1], best[2], best[3]])


def run_method(method, inst):
    row = {"method": method, "proven_optimal": False}
    t0 = time.perf_counter()
    if method == "gurobi":
        r = gurobi_exact(inst, GUROBI_TIME_LIMIT)
        row.update(status=r["status"], proven_optimal=r["proven_optimal"], runtime_s=r["runtime"],
                   n_vars=r.get("n_vars"), n_constrs=r.get("n_constrs"), message=r["message"])
        plan = r["plan"]
    elif method == "grasp":
        r = grasp(inst, **GRASP_SETTINGS)
        plan = r["plan"]
        row.update(status="DONE", runtime_s=r["runtime"], iterations=r["iterations"],
                   f_at10=best_at(r["history"], 10, r["iterations"]),
                   f_at50=best_at(r["history"], 50, r["iterations"]))
    else:
        fn = {"do_nothing": do_nothing, "myopic_greedy": myopic_greedy, "p2_greedy": greedy}[method]
        plan = fn(inst)
        row.update(status="DONE", runtime_s=time.perf_counter() - t0)
    if plan is not None:
        row["valid"] = bool(is_valid(inst, plan) and evaluate(inst, plan, "robust")["feasible"])
        row.update(goals_cols(inst, plan))
    return row


def read_rows(path):
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def environment():
    try:
        import gurobipy
        grb = ".".join(map(str, gurobipy.gurobi.version()))
        try:
            lic = gurobipy.Env().getParamInfo("LicenseID")  # may fail on pip licence
        except Exception:
            lic = None
    except ImportError:
        grb, lic = None, None
    cpu = platform.processor()
    try:
        cpu = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except Exception:
        pass
    return {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": platform.platform(), "cpu": cpu,
            "cores": os.cpu_count(), "python": platform.python_version(), "gurobi": grb,
            "gurobi_licence_info": str(lic), "grasp": GRASP_SETTINGS, "gurobi_time_limit_s": GUROBI_TIME_LIMIT}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true", help="small subset, separate output file")
    ap.add_argument("--retry-exact", action="store_true", help="re-run Gurobi rows that are not OPTIMAL")
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    name = "benchmark_pilot" if args.pilot else "benchmark_runs"
    out = RESULTS / f"{name}.csv"
    env = environment()
    (RESULTS / f"{name}_environment.json").write_text(json.dumps(env, indent=2))
    print(f"machine: {env['cpu']}, {env['cores']} cores, Python {env['python']}, Gurobi {env['gurobi']}")

    rows = read_rows(out)
    if args.retry_exact:
        before = len(rows)
        rows = [r for r in rows if not (r["method"] == "gurobi" and r["status"] != "OPTIMAL")]
        print(f"retry-exact: {before - len(rows)} Gurobi rows will be re-run")
    done = {(r["instance_id"], r["method"]) for r in rows}

    specs = pilot_specs() if args.pilot else list(instance_specs())
    t_start = time.perf_counter()
    for n, (iid, source, region, case, build) in enumerate(specs, 1):
        todo = [m for m in METHODS if (iid, m) not in done]
        if not todo:
            continue
        inst = build()
        meta = {"instance_id": iid, "source": source, "region": region, "case": case, "n_ambulances": inst.nI,
                "n_bases": inst.nJ, "n_areas": inst.nV, "T": inst.T, "n_sleeping": len(inst.S),
                "seed": iid.rsplit("seed", 1)[1]}
        if not inst.robust_guaranteed_feasible():
            rows.append({**meta, "method": "instance", "status": "INFEASIBLE",
                         "message": "capacity condition fails (Model R has no valid plan)"})
            done.update((iid, m) for m in METHODS)
            write_rows(out, rows)
            continue
        for m in todo:
            rows.append({**meta, **run_method(m, inst)})
        write_rows(out, rows)                                     # save after every instance
        print(f"[{n}/{len(specs)}] {iid} done ({time.perf_counter() - t_start:.0f} s)", flush=True)
    print(f"finished: {len(rows)} rows in {out}")


if __name__ == "__main__":
    main()
