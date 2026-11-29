"""Sanity check of the baselines on Person 2's 55 small instances (same generator, same seeds),
against Gurobi's proven Model R optimum. This is a CHECK, not the final benchmark (Phase 3).

For each method: how many plans are optimal, and for the others the FIRST goal on which
they lose to the optimum (Model R is lexicographic, so that is what "worse" means).

Run from the repo folder:   .venv/bin/python person4/checks/check_baselines.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # the person4 folder
import _paths  # noqa: E402,F401
sys.path.insert(0, str(_paths.REPO / "person2" / "checks"))

from check_construction import small_instances                     # noqa: E402  (Person 2's 55 instances)
from scoring import is_valid, key                                  # noqa: E402
from construction import greedy                                    # noqa: E402
from grasp import grasp                                            # noqa: E402
from ambulance.model import solve_robust                           # noqa: E402
from baselines import do_nothing, myopic_greedy                    # noqa: E402

METHODS = {
    "do_nothing": do_nothing,
    "myopic_greedy": myopic_greedy,
    "p2_greedy (beta=0)": greedy,
    "GRASP (beta=.25, 50 it)": lambda inst: grasp(inst, beta=0.25, iterations=50, seed=0)["plan"],
}


def first_losing_goal(k, opt):
    for g in range(3):
        if k[g] != opt[g]:
            return g + 1
    return 4 if k[3] - opt[3] > 1e-9 else 0      # 0 = optimal


def main():
    stats = {m: [0] * 5 for m in METHODS}
    n = 0
    for inst in small_instances():
        res = solve_robust(inst, time_limit=60)
        if res["status"] != "OPTIMAL":
            print(f"{inst.name}: Gurobi {res['status']}, skipped")
            continue
        n += 1
        opt = key(inst, res["assignment"])
        for name, method in METHODS.items():
            plan = method(inst)
            assert is_valid(inst, plan), (name, inst.name)
            g = first_losing_goal(key(inst, plan), opt)
            assert g >= 0
            stats[name][g] += 1
    print(f"{n} instances with a proven optimum\n")
    print(f"{'method':26s} optimal  loses on goal 1 / 2 / 3 / 4")
    for name, s in stats.items():
        print(f"{name:26s} {s[0]:3d}/{n}   {s[1]:3d} / {s[2]:3d} / {s[3]:3d} / {s[4]:3d}")


if __name__ == "__main__":
    main()
