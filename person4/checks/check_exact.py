"""Phase 2 checks of the exact solvers on Person 3's official instances.

1. Gurobi on all 200 catalog scenarios: status and runtime.
2. Gurobi = brute force on every catalog scenario small enough to enumerate.
3. Size probe: the largest |I| Gurobi (pip licence) still solves to proven optimality,
   using Person 3's generator (person3/official_instances.py::create_instance) beyond the
   catalog's |I| in {4, 8}.

Writes person4/results/exact_catalog.csv and person4/results/exact_size_probe.csv.
Run from the repo folder:   .venv/bin/python person4/checks/check_exact.py
"""
import platform
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # the person4 folder
import _paths  # noqa: E402,F401
sys.path.insert(0, str(_paths.REPO))

from person3.catalog import instance_from_row, read_catalog        # noqa: E402  (Person 3)
from person3.official_instances import create_instance             # noqa: E402
from exact import brute_force, gurobi_exact, same_key              # noqa: E402
from scoring import is_valid                                        # noqa: E402

OUT = _paths.REPO / "person4" / "results"
TIME_LIMIT = 60
BRUTE_MAX = 300_000
PROBE = {   # region, case, T (the stricter T of the catalog), sizes to try
    "madrid": (1, 10, [4, 8, 12, 16, 20, 24, 30]),
    "edmonton": (1, 8, [4, 8, 12, 16, 20, 30, 40]),
    "fez1": (1, 20, [4, 8, 12, 16, 20, 24, 30]),
    "fez2": (2, 20, [4, 8, 12, 16, 20, 30, 40]),
    "fez3": (3, 20, [4, 8, 12, 16, 20, 30]),
}
SEEDS = [0, 1, 2]


def catalog_check():
    rows = []
    for _, row in read_catalog().iterrows():
        inst = instance_from_row(row)
        g = gurobi_exact(inst, TIME_LIMIT)
        b = brute_force(inst, max_plans=BRUTE_MAX)
        if g["plan"] is not None:
            assert is_valid(inst, g["plan"]), row["scenario_id"]
        agree = None
        if g["status"] == "OPTIMAL" and b["status"] == "OPTIMAL":
            agree = same_key(g["key"], b["key"])
        rows.append({"scenario_id": row["scenario_id"], "region": row["region"], "case": row["case"],
                     "n_ambulances": inst.nI, "n_bases": inst.nJ, "n_areas": inst.nV,
                     "gurobi_status": g["status"], "gurobi_s": round(g["runtime"], 3),
                     "n_vars": g.get("n_vars"), "n_constrs": g.get("n_constrs"),
                     "brute_status": b["status"], "brute_s": round(b["runtime"], 3),
                     "brute_plans": b.get("plans_enumerated"), "agree": agree,
                     "f1": g["key"][0] if g["key"] else None, "f2": g["key"][1] if g["key"] else None,
                     "f3": g["key"][2] if g["key"] else None, "f4": -g["key"][3] if g["key"] else None})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "exact_catalog.csv", index=False)
    print("1. Gurobi on Person 3's catalog (200 scenarios), status by region/case:")
    print(df.groupby(["region", "case", "n_ambulances", "gurobi_status"]).size().unstack(fill_value=0))
    print(f"\n   runtime of OPTIMAL solves: median {df[df.gurobi_status == 'OPTIMAL'].gurobi_s.median():.2f} s, "
          f"max {df[df.gurobi_status == 'OPTIMAL'].gurobi_s.max():.2f} s")
    both = df[df.agree.notna()]
    print(f"\n2. Gurobi vs brute force: compared on {len(both)} scenarios, "
          f"agree on {int(both.agree.sum())}, disagree on {int((~both.agree.astype(bool)).sum())}")


def size_probe():
    rows = []
    for label, (case, T, sizes) in PROBE.items():
        region = "fez" if label.startswith("fez") else label
        for nI in sizes:
            for seed in SEEDS:
                inst = create_instance(region, nI, seed, n_sleeping=2, T=T, case=case)
                if not inst.robust_guaranteed_feasible():
                    rows.append({"region": label, "n_ambulances": nI, "seed": seed, "status": "INFEASIBLE"})
                    continue
                g = gurobi_exact(inst, TIME_LIMIT)
                rows.append({"region": label, "n_bases": inst.nJ, "n_areas": inst.nV, "n_ambulances": nI,
                             "seed": seed, "status": g["status"], "runtime_s": round(g["runtime"], 3),
                             "n_vars": g.get("n_vars"), "n_constrs": g.get("n_constrs")})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "exact_size_probe.csv", index=False)
    print(f"\n3. Size probe (3 seeds each, 2 sleeping bases, time limit {TIME_LIMIT} s):")
    print(df.groupby(["region", "n_ambulances", "status"]).size().unstack(fill_value=0))
    ok = df[df.status == "OPTIMAL"]
    print("\n   median runtime of OPTIMAL solves (s):")
    print(ok.groupby(["region", "n_ambulances"]).runtime_s.median().unstack())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    print(f"machine: {platform.platform()}, Python {platform.python_version()}\n")
    catalog_check()
    size_probe()
