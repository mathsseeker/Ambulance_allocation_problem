"""Tests for the benchmark runner helpers and the scoring of results (no Gurobi needed)."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "experiments"))
from run_benchmarks import best_at, instance_specs   # noqa: E402
from summarize import first_goal_lost, score          # noqa: E402


def test_best_at_uses_only_first_n_iterations():
    history = [(0.1, 1, (2, 0, 0, 0.5)), (0.2, 7, (1, 0, 0, 0.4)), (0.9, 60, (0, 0, 0, 0.3))]
    assert json.loads(best_at(history, 10, 100)) == [1, 0, 0, 0.4]
    assert json.loads(best_at(history, 50, 100)) == [1, 0, 0, 0.4]
    assert best_at(history, 50, 23) is None                 # stopped before 50 iterations


def test_first_goal_lost_follows_priority_order():
    ref = {"f1": 0, "f2": 5, "f3": 1, "f4": 0.6}
    assert first_goal_lost({"f1": 0, "f2": 5, "f3": 1, "f4": 0.6}, ref) == 0
    assert first_goal_lost({"f1": 1, "f2": 0, "f3": 0, "f4": 0.9}, ref) == 1     # better below, still loses
    assert first_goal_lost({"f1": 0, "f2": 5, "f3": 2, "f4": 0.9}, ref) == 3
    assert first_goal_lost({"f1": 0, "f2": 5, "f3": 1, "f4": 0.5}, ref) == 4
    assert first_goal_lost({"f1": 0, "f2": 4, "f3": 1, "f4": 0.6}, ref) == -2    # beats the reference = bug


def test_reference_is_proven_optimum_or_best_known():
    base = dict(source="x", region="madrid", case=1, n_ambulances=4, valid=True, f_at10=None, f_at50=None,
                iterations=None, runtime_s=0.1)
    rows = [dict(base, instance_id="a", method="gurobi", status="OPTIMAL", f1=0, f2=0, f3=0, f4=0.8),
            dict(base, instance_id="a", method="do_nothing", status="DONE", f1=0, f2=0, f3=0, f4=0.6),
            dict(base, instance_id="b", method="gurobi", status="SIZE_LIMIT", f1=None, f2=None, f3=None, f4=None),
            dict(base, instance_id="b", method="grasp", status="DONE", f1=0, f2=1, f3=0, f4=0.7),
            dict(base, instance_id="b", method="do_nothing", status="DONE", f1=0, f2=3, f3=0, f4=0.9)]
    s = score(pd.DataFrame(rows)).set_index(["instance_id", "method"])
    assert s.loc[("a", "do_nothing"), "ref_type"] == "proven"
    assert abs(s.loc[("a", "do_nothing"), "cov_gap_pct"] - 25.0) < 1e-9
    assert s.loc[("b", "grasp"), "ref_type"] == "best_known"
    assert s.loc[("b", "grasp"), "first_goal_lost"] == 0
    assert s.loc[("b", "do_nothing"), "first_goal_lost"] == 2


def test_instance_ids_are_unique_and_include_catalog():
    ids = [spec[0] for spec in instance_specs()]
    assert len(ids) == len(set(ids)) == 460
    assert sum(not i.startswith("ext_") for i in ids) == 200
