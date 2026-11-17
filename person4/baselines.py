"""Simple baselines for Model R, to benchmark Person 2's GRASP against.

Both baselines return a plan {ambulance i: base j} that obeys Model R's 3 hard rules
((1) one base each, (3) capacity, (6) no sleeping base), and are scored with the SAME
lexicographic key as GRASP (person2/scoring.py::key) - so all methods solve one problem.

    do_nothing(inst)      -> keep every ambulance where it is; move only those forced to
    myopic_greedy(inst)   -> one ambulance at a time, to the base that adds most coverage

do_nothing   = "no optimisation" reference: what happens if the dispatcher does nothing.
myopic_greedy = the obvious single-criterion rule. It looks ONLY at goal 4 (coverage),
               ignoring the 2T rule, overtime and the move limit, and it never revisits
               a decision. It is deliberately different from Person 2's greedy() (which is
               GRASP's construction with beta = 0 and uses the full 4-goal key).

Ties are broken deterministically (prefer the current base, then the lowest base index),
so both baselines give the same plan every run.
"""
import _paths  # noqa: F401

from scoring import PlanState, has_valid_plan   # Person 2's scorer (uses Person 1's Instance)


def _check(inst):
    if not has_valid_plan(inst):
        raise ValueError("no valid plan exists: some base holds more fixed ambulances than its "
                         "capacity, or the awake bases do not have room for all free ambulances")


def _has_room(inst, n, j):
    """Base j is awake (not in S) and has a free spot, given n[j] ambulances there now."""
    return j not in inst.S and n[j] < inst.C[j]


def do_nothing(inst):
    """Pass 1: every ambulance whose current base delta_i is awake and has room stays there
    (in index order). Pass 2: each remaining ambulance (its base is sleeping or full) goes to
    the nearest base with room, nearest = shortest driving time g[delta_i, j]."""
    _check(inst)
    state = PlanState(inst, {})
    forced = []
    for i in range(inst.nI):
        j = int(inst.delta[i])
        if _has_room(inst, state.n, j):
            state.apply([(i, j)])
        else:
            forced.append(i)
    for i in forced:
        here = int(inst.delta[i])
        open_ = [j for j in range(inst.nJ) if _has_room(inst, state.n, j)]
        j = min(open_, key=lambda j: (inst.g[here, j], j))
        state.apply([(i, j)])
    return state.plan


def myopic_greedy(inst):
    """Ambulances in index order; each goes to the open base that gives the largest goal 4
    (expected coverage within T, minus moving cost and uncovered penalty) of the partial plan.
    Goals 1-3 are ignored when choosing; they are still counted when the plan is scored."""
    _check(inst)
    state = PlanState(inst, {})
    for i in range(inst.nI):
        here = int(inst.delta[i])
        open_ = [j for j in range(inst.nJ) if _has_room(inst, state.n, j)]
        # key_after(...)[3] = -f4, so the smallest value = the largest coverage
        j = min(open_, key=lambda j: (state.key_after([(i, j)])[3], j != here, j))
        state.apply([(i, j)])
    return state.plan
