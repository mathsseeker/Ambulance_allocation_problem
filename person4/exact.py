"""Exact solvers for Model R, to measure how far heuristics are from the true optimum.

Two independent exact methods, both returning the PROVEN lexicographic optimum of Model R
(goal 1, then 2, then 3, then 4 - the same key as person2/scoring.py::key):

    gurobi_exact(inst, time_limit=60)  -> wraps Person 1's solve_robust (hierarchical MIP, gap 0)
    brute_force(inst, max_plans=2e6)   -> tries EVERY valid plan (complete enumeration)

Both return a dict:
    method, status, proven_optimal, plan, key, goals, runtime, plus method-specific fields.

status:
    OPTIMAL     the plan is a proven optimum (proven_optimal = True)
    TIME_LIMIT  Gurobi stopped early; plan (if any) is only the best found  (proven_optimal = False)
    SIZE_LIMIT  too big: Gurobi pip licence (2000 vars/constrs) or brute force over max_plans
    INFEASIBLE  no valid plan exists (capacity condition fails)
    ERROR       anything else (message says what)
Only OPTIMAL results may be used as "optimum" in an optimality gap.

Brute force complexity: each free ambulance can go to any awake base with room, so up to
|J \\ S| ** |I| plans (e.g. 8 bases, 6 ambulances = 262,144; 16 bases, 6 = 16.8 million).
It is only a CHECK of Gurobi on tiny instances; Gurobi is the exact solver of the benchmark.
"""
import math
import time

import numpy as np

import _paths  # noqa: F401
from scoring import first_three_goals, goal4, goals, has_valid_plan, key   # Person 2's scorer


def _result(method, inst):
    return {"method": method, "instance": inst.name, "status": None, "proven_optimal": False,
            "plan": None, "key": None, "goals": None, "runtime": 0.0, "message": ""}


def gurobi_exact(inst, time_limit=60):
    """Person 1's Model R MIP (src/ambulance/model.py::solve_robust), re-scored with key()."""
    from ambulance.model import solve_robust          # imported here: brute force needs no Gurobi
    res = _result("gurobi", inst)
    t0 = time.perf_counter()
    r = solve_robust(inst, time_limit=time_limit)
    res["runtime"] = time.perf_counter() - t0
    res.update(n_vars=r.get("n_vars"), n_constrs=r.get("n_constrs"), message=r.get("message", ""))
    status = r["status"]
    res["status"] = "INFEASIBLE" if status == "PRECHECK_FAILED" else status
    if r.get("assignment"):
        plan = {int(i): int(j) for i, j in r["assignment"].items()}
        res.update(plan=plan, key=key(inst, plan), goals=goals(inst, plan))
    res["proven_optimal"] = res["status"] == "OPTIMAL"
    return res


def count_plans_upper_bound(inst):
    """|awake bases| ** |I|: the number of plans before capacity is taken into account."""
    return (inst.nJ - len(inst.S)) ** inst.nI


def brute_force(inst, max_plans=2_000_000):
    """Depth-first enumeration of every valid plan; keeps the smallest key.

    Counts (ambulances per base, per area within T / 2T, overtime, moves) are updated
    incrementally as ambulances are placed and removed. Goal 4 is only computed when a full
    plan ties the best plan on goals 1-3 (otherwise it cannot win)."""
    res = _result("brute_force", inst)
    t0 = time.perf_counter()
    if not has_valid_plan(inst):
        res.update(status="INFEASIBLE", message="no valid plan exists")
        return res
    bound = count_plans_upper_bound(inst)
    res["plans_upper_bound"] = bound
    if bound > max_plans:
        res.update(status="SIZE_LIMIT", message=f"{bound:,} candidate plans > max_plans {max_plans:,}")
        return res

    awake = [j for j in range(inst.nJ) if j not in inst.S]
    n = inst.e.copy()
    reach_2T = inst.b.T @ n
    k = inst.a.T @ n
    ot = inst.ot
    delta = inst.delta
    plan = {}
    best = {"key": None, "plan": None, "count": 0}
    state = {"overtime": 0, "moves": 0}

    def leaf():
        best["count"] += 1
        f123 = first_three_goals(inst, reach_2T, state["overtime"], state["moves"])
        if best["key"] is not None and f123 > best["key"][:3]:
            return
        kk = (*f123, -goal4(inst, plan, k))
        if best["key"] is None or kk < best["key"]:
            best["key"], best["plan"] = kk, dict(plan)

    def place(i):
        if i == inst.nI:
            leaf()
            return
        for j in awake:
            if n[j] >= inst.C[j]:
                continue
            plan[i] = j
            n[j] += 1
            reach_2T[:] += inst.b[j]
            k[:] += inst.a[j]
            state["overtime"] += int(ot[i, j])
            state["moves"] += j != delta[i]
            place(i + 1)
            n[j] -= 1
            reach_2T[:] -= inst.b[j]
            k[:] -= inst.a[j]
            state["overtime"] -= int(ot[i, j])
            state["moves"] -= j != delta[i]
            del plan[i]

    place(0)
    res.update(status="OPTIMAL", proven_optimal=True, plan=best["plan"], key=best["key"],
               goals=goals(inst, best["plan"]), plans_enumerated=best["count"],
               runtime=time.perf_counter() - t0)
    return res


def same_key(k1, k2, tol=1e-9):
    """Two keys are equal: goals 1-3 exactly, goal 4 up to rounding."""
    return k1[:3] == k2[:3] and math.isclose(k1[3], k2[3], abs_tol=tol)
