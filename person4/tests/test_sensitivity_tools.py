"""Scoring of the sensitivity runs: each heuristic row is compared with Gurobi on the SAME setting."""
import pandas as pd

from summarize_sensitivity import score


def _row(part, param, value, method, f, status="DONE", beta=None):
    return {"part": part, "param": param, "value": value, "instance_id": "x_seed0", "method": method,
            "status": status, "beta": beta, "grasp_seed": 0, "f1": f[0], "f2": f[1], "f3": f[2], "f4": f[3],
            "f_at10": None, "f_at25": None, "f_at50": None, "runtime_s": 1.0}


def test_reference_is_same_setting():
    raw = pd.DataFrame([
        _row("model", "q", "0.1", "gurobi", (0, 0, 1, 0.9), "OPTIMAL"),
        _row("model", "q", "0.5", "gurobi", (0, 0, 1, 0.5), "OPTIMAL"),
        _row("model", "q", "0.1", "grasp", (0, 0, 1, 0.9)),         # equal to q = 0.1 optimum
        _row("model", "q", "0.5", "grasp", (0, 0, 2, 0.6)),         # loses on goal 3 at q = 0.5
    ])
    s = score(raw).set_index(["value", "method"])
    assert s.loc[("0.1", "grasp"), "hit"] == 1 and s.loc[("0.1", "grasp"), "first_goal_lost"] == 0
    assert s.loc[("0.5", "grasp"), "hit"] == 0 and s.loc[("0.5", "grasp"), "first_goal_lost"] == 3


def test_grasp_part_uses_single_gurobi_row_and_history():
    raw = pd.DataFrame([
        _row("grasp", "-", "-", "gurobi", (1, 5, 0, 0.4), "OPTIMAL"),
        {**_row("grasp", "beta", "0.25", "grasp", (1, 5, 0, 0.4), beta=0.25), "f_at10": "[2, 0, 0, 0.5]"},
    ])
    s = score(raw).set_index("method")
    assert s.loc["grasp", "hit"] == 1
    assert s.loc["grasp@10", "first_goal_lost"] == 1      # worse on the 2T goal after 10 iterations
