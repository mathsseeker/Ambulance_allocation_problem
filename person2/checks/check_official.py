"""GRASP vs Gurobi on Person 3's 200 official scenarios (person3/scenarios_multiregion.csv).

For each feasible scenario: GRASP (beta = 0.25, 50 iterations, seed 0) and Gurobi (Model R, Person 1).
Counts how often GRASP reaches Gurobi's optimum, by region. Scenarios that Gurobi's free pip licence
cannot solve (too many variables) are counted separately.

Run from the repo folder:   .venv/bin/python person2/checks/check_official.py
"""
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "person2"))
from person3.catalog import read_catalog, instance_from_row     # noqa: E402  (Person 3's instances)
from scoring import is_valid, key, has_valid_plan              # noqa: E402
from grasp import grasp                                        # noqa: E402
from check_construction import same_key                        # noqa: E402
from ambulance.model import solve_robust                       # noqa: E402  (Person 1's Gurobi)


def main():
    stats = defaultdict(lambda: defaultdict(float))
    for _, row in read_catalog().iterrows():
        inst = instance_from_row(row)
        s = stats[row["region"]]
        s["scenarios"] += 1
        if not has_valid_plan(inst):
            s["no valid plan"] += 1
            continue
        r = grasp(inst, beta=0.25, iterations=50, seed=0)
        assert is_valid(inst, r["plan"])
        s["grasp seconds"] += r["runtime"]
        try:
            t0 = time.perf_counter()
            opt = solve_robust(inst, time_limit=60)["assignment"]
            s["gurobi seconds"] += time.perf_counter() - t0
        except Exception as error:                          # licence size limit
            s["gurobi could not solve"] += 1
            s["last error"] = 0
            print(f"  {row['scenario_id']}: Gurobi failed ({str(error)[:60]})", flush=True)
            continue
        s["compared"] += 1
        s["grasp optimal"] += same_key(key(inst, r["plan"]), key(inst, opt))

    print(f"\n{'region':10s} {'scenarios':>9s} {'compared':>9s} {'GRASP optimal':>14s} "
          f"{'Gurobi failed':>14s} {'GRASP s/run':>12s} {'Gurobi s/run':>13s}")
    total = defaultdict(float)
    for region, s in stats.items():
        n = max(1, s["compared"])
        print(f"{region:10s} {s['scenarios']:9.0f} {s['compared']:9.0f} {s['grasp optimal']:14.0f} "
              f"{s['gurobi could not solve']:14.0f} {s['grasp seconds'] / n:12.3f} {s['gurobi seconds'] / n:13.3f}")
        for k in ("scenarios", "compared", "grasp optimal", "gurobi could not solve", "no valid plan"):
            total[k] += s[k]
    print(f"\nTOTAL: GRASP optimal on {total['grasp optimal']:.0f} of {total['compared']:.0f} compared scenarios "
          f"({total['gurobi could not solve']:.0f} too big for the pip licence, {total['no valid plan']:.0f} with no valid plan)")


if __name__ == "__main__":
    main()
