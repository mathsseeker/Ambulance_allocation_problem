"""Tests for Person 4's baselines (no Gurobi needed).

Run from the repo folder:   .venv/bin/python -m pytest person4/tests -v
"""
import pytest

from conftest import tiny
from baselines import do_nothing, myopic_greedy
from scoring import goals, is_valid, key
from instances import random_instance, load_map
from ambulance.evaluate import evaluate

LONG = 1000   # minutes of shift left: no overtime possible


# ---------- do_nothing, by hand ----------

def test_do_nothing_keeps_everyone():
    inst = tiny(delta=[0, 1], home=[0, 1], shift=[LONG] * 2)
    assert do_nothing(inst) == {0: 0, 1: 1}


def test_do_nothing_forced_by_sleeping_base():
    # base 0 sleeps; ambulance 0 is there -> nearest open base from 0 is base 2 (10 min) not base 1 (30)
    inst = tiny(delta=[0, 1], home=[1, 1], shift=[LONG] * 2, S=[0])
    assert do_nothing(inst) == {0: 2, 1: 1}


def test_do_nothing_forced_by_capacity():
    # three ambulances at base 1, capacity 2: the third (index 2) moves to nearest open base = 2 (10 min)
    inst = tiny(delta=[1, 1, 1], home=[1, 1, 1], shift=[LONG] * 3)
    assert do_nothing(inst) == {0: 1, 1: 1, 2: 2}


# ---------- myopic_greedy, by hand ----------

def test_greedy_spreads_for_coverage():
    # both start at base 2 (covers nothing within T). First ambulance -> base 0 (d = 0.6 > 0.4);
    # second: base 0 again adds 0.6*0.3*0.7 = 0.126, base 1 adds 0.4*0.7 = 0.28 -> base 1
    inst = tiny(delta=[2, 2], home=[2, 2], shift=[LONG] * 2)
    assert myopic_greedy(inst) == {0: 0, 1: 1}


def test_greedy_moves_for_coverage_else_stays():
    # one ambulance already at base 1; base 0 would add more (0.6 vs 0.4), so it moves:
    inst = tiny(delta=[1], home=[1], shift=[LONG])
    assert myopic_greedy(inst) == {0: 0}
    # with base 0 asleep: base 1 covers area 1 (0.28), base 2 covers nothing -> stays at 1
    inst = tiny(delta=[1], home=[1], shift=[LONG], S=[0])
    assert myopic_greedy(inst) == {0: 1}


def test_greedy_ignores_overtime_by_design():
    # 15 min of shift left, home base 1. Coverage says base 0 (0.42 > 0.28) -> 30 min overtime... ;
    # the 4-goal key would prefer base 1. This is the weakness the benchmark should expose.
    inst = tiny(delta=[1], home=[1], shift=[15])
    plan = myopic_greedy(inst)
    assert plan == {0: 0}
    assert goals(inst, plan)[1] > 0                           # overtime caused
    assert key(inst, {0: 1}) < key(inst, plan)               # the full objective prefers staying


def test_no_valid_plan_raises():
    inst = tiny(delta=[0, 0, 0], home=[1, 1, 1], shift=[LONG] * 3, S=[0, 1], C=(2, 2, 2))
    for method in (do_nothing, myopic_greedy):
        with pytest.raises(ValueError):
            method(inst)


# ---------- validity on many random instances, cross-checked with Person 1's evaluate() ----------

@pytest.mark.parametrize("dataset", ["madrid", "edmonton", "fez"])
@pytest.mark.parametrize("seed", range(10))
def test_valid_and_deterministic_on_random(dataset, seed):
    region = load_map(dataset)
    inst = random_instance(region, n_ambulances=8, seed=seed, n_sleeping=2)
    for method in (do_nothing, myopic_greedy):
        plan = method(inst)
        assert is_valid(inst, plan)                                   # Person 2's check
        assert evaluate(inst, plan, "robust")["feasible"]             # Person 1's independent check
        assert method(inst) == plan                                   # deterministic
        ev = evaluate(inst, plan, "robust")
        f1, f2, f3, f4 = goals(inst, plan)                            # both scorers agree
        assert (f1, f2, f3) == (ev["n_violated_9"], ev["overtime_minutes"], ev["extra_moves"])
        assert f4 == pytest.approx(ev["regular"])
