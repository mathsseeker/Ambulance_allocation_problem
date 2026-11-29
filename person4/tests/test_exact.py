"""Tests for Person 4's exact solvers.

Brute-force tests need no Gurobi; Gurobi tests are skipped if gurobipy is missing.
Run from the repo folder:   .venv/bin/python -m pytest person4/tests -v
"""
import itertools

import pytest

from conftest import tiny
from exact import brute_force, gurobi_exact, same_key
from scoring import is_valid, key
from instances import load_map, random_instance

LONG = 1000

try:
    import gurobipy  # noqa: F401
    HAVE_GUROBI = True
except ImportError:
    HAVE_GUROBI = False
needs_gurobi = pytest.mark.skipif(not HAVE_GUROBI, reason="gurobipy not installed")


def naive_best_key(inst):
    """The simplest possible exact method (same as Person 2's test): every base for every ambulance."""
    best = None
    for bases in itertools.product(range(inst.nJ), repeat=inst.nI):
        plan = dict(enumerate(bases))
        if is_valid(inst, plan) and (best is None or key(inst, plan) < best):
            best = key(inst, plan)
    return best


# ---------- brute force, by hand on the tiny map ----------

def test_brute_force_spreads_two_ambulances():
    # best: one at base 0 (area 0) and one at base 1 (area 1), coverage 0.7; nobody has to move
    inst = tiny(delta=[0, 1], home=[0, 1], shift=[LONG] * 2)
    r = brute_force(inst)
    assert r["status"] == "OPTIMAL" and r["proven_optimal"]
    assert r["plan"] == {0: 0, 1: 1}
    assert r["key"][:3] == (0, 0, 0) and -r["key"][3] == pytest.approx(0.7)


def test_brute_force_respects_priority_order():
    # one ambulance at base 1, home base 1, 15 min of shift left.
    #   base 1 (stay):  goal 1 = 1 (area 0 out of 2T reach), overtime 0
    #   base 2:         goal 1 = 0 (base 2 reaches both areas within 2T), overtime 10 + 10 - 15 = 5
    #   base 0:         goal 1 = 1, overtime 45
    # Goal 1 comes first, so the optimum accepts 5 min of overtime and goes to base 2.
    inst = tiny(delta=[1], home=[1], shift=[15])
    r = brute_force(inst)
    assert r["plan"] == {0: 2}
    assert r["key"][:3] == (0, 5, 0)


def test_brute_force_counts_only_valid_plans():
    # 3 awake bases with capacity 2, three ambulances: 27 plans minus the 3 with all at one base = 24
    inst = tiny(delta=[0, 1, 2], home=[0, 1, 2], shift=[LONG] * 3)
    assert brute_force(inst)["plans_enumerated"] == 24


def test_brute_force_size_limit_and_infeasible():
    inst = tiny(delta=[0, 1, 2], home=[0, 1, 2], shift=[LONG] * 3)
    assert brute_force(inst, max_plans=10)["status"] == "SIZE_LIMIT"
    bad = tiny(delta=[0, 0, 0], home=[2, 2, 2], shift=[LONG] * 3, S=[0, 1])
    assert brute_force(bad)["status"] == "INFEASIBLE"


@pytest.mark.parametrize("seed", range(20))
def test_brute_force_equals_naive_enumeration(seed):
    inst = random_instance(load_map("madrid"), n_ambulances=4, seed=seed, n_sleeping=seed % 3,
                           capacity=1 + seed % 2, T=8, M=seed % 3, shift_max=120)
    r = brute_force(inst)
    assert is_valid(inst, r["plan"])
    assert same_key(r["key"], naive_best_key(inst))


# ---------- Gurobi = brute force ----------

@needs_gurobi
@pytest.mark.parametrize("seed", range(30))
def test_gurobi_equals_brute_force(seed):
    name = ["madrid", "edmonton"][seed % 2]
    n_amb = 2 + seed % 4 if name == "madrid" else 2 + seed % 3      # keeps brute force under ~1 s
    inst = random_instance(load_map(name), n_ambulances=n_amb, seed=seed, n_sleeping=seed % 3,
                           T=[8, 10, 12][seed % 3], M=seed % 3, shift_max=200)
    g, b = gurobi_exact(inst), brute_force(inst)
    assert g["status"] == b["status"] == "OPTIMAL"
    assert is_valid(inst, g["plan"])
    assert same_key(g["key"], b["key"])


@needs_gurobi
def test_gurobi_infeasible_reported():
    bad = tiny(delta=[0, 0, 0], home=[2, 2, 2], shift=[LONG] * 3, S=[0, 1])
    r = gurobi_exact(bad)
    assert r["status"] == "INFEASIBLE" and not r["proven_optimal"] and r["plan"] is None
