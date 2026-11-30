"""Score the Phase 4 sensitivity runs against Gurobi's proven optimum and write tables.

For every heuristic row, the reference is the Gurobi row of the SAME instance and the SAME parameter
setting (OPTIMAL only). hit = 1 when the row has the same four goals (goal 4 within summarize.TOL),
first_goal_lost as in summarize.py.

Input:  person4/results/sensitivity_runs.csv
Output: person4/results/sensitivity_scored.csv, person4/results/sensitivity_summary.md
Run from the repo folder:   .venv/bin/python person4/experiments/summarize_sensitivity.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from summarize import TOL, first_goal_lost      # noqa: E402

RESULTS = Path(__file__).resolve().parent.parent / "results"
DEFAULTS = dict(T_mult=1.0, q=0.3, alpha=0.97, M=2, capacity="default")
SETTING = ["part", "param", "value", "instance_id"]


def expand_iterations(df):
    """grasp@10 / @25 / @50 rows from the stored history (same run, read earlier)."""
    extra = []
    for _, r in df[(df.method == "grasp") & (df.part == "grasp")].iterrows():
        for n in (10, 25, 50):
            v = r[f"f_at{n}"]
            if isinstance(v, str) and v:
                e = r.copy()
                e["method"], e["runtime_s"] = f"grasp@{n}", np.nan
                e["f1"], e["f2"], e["f3"], e["f4"] = json.loads(v)
                extra.append(e)
    return pd.concat([df, pd.DataFrame(extra)], ignore_index=True) if extra else df


def score(raw):
    df = raw.copy()
    df["value"] = df["value"].astype(str)
    # In part "grasp" there is one Gurobi row per instance (param "-"): attach it to every beta row.
    ok = df[(df.method == "gurobi") & (df.status == "OPTIMAL")]
    ref_model = ok[ok.part == "model"].set_index(SETTING)
    ref_grasp = ok[ok.part == "grasp"].set_index("instance_id")
    df = expand_iterations(df)
    hits, lost = [], []
    for _, r in df.iterrows():
        if pd.isna(r.f1) or r.method == "gurobi":
            hits.append(np.nan if pd.isna(r.f1) else 1.0)
            lost.append(np.nan if pd.isna(r.f1) else 0)
            continue
        try:
            ref = ref_grasp.loc[r.instance_id] if r.part == "grasp" else ref_model.loc[tuple(r[SETTING])]
        except KeyError:
            hits.append(np.nan)
            lost.append(np.nan)
            continue
        fl = first_goal_lost(r, ref)
        lost.append(fl)
        hits.append(float(fl == 0))
    df["first_goal_lost"] = lost
    df["hit"] = hits
    return df


def beta_table(s):
    a = s[(s.part == "grasp") & s.method.str.startswith("grasp")]
    rows = []
    for beta, g in a.groupby("beta"):
        full = g[g.method == "grasp"]
        per_seed = full.groupby("grasp_seed").hit.mean() * 100
        rows.append({"beta": beta, "runs": len(full),
                     "= optimum after 10 it.": f"{100 * g[g.method == 'grasp@10'].hit.mean():.0f}%",
                     "after 25": f"{100 * g[g.method == 'grasp@25'].hit.mean():.0f}%",
                     "after 50": f"{100 * g[g.method == 'grasp@50'].hit.mean():.0f}%",
                     "after 100": f"{100 * full.hit.mean():.0f}%",
                     "worst / best seed": f"{per_seed.min():.0f}% / {per_seed.max():.0f}%",
                     "lose on goal 1-2": int(full.first_goal_lost.isin([1, 2]).sum()),
                     "median runtime s": f"{full.runtime_s.median():.2f}"})
    return pd.DataFrame(rows)


def seed_table(s):
    """Per instance (beta 0.25): in how many of the 5 seeds does GRASP find the optimum?"""
    g = s[(s.part == "grasp") & (s.method == "grasp") & (s.beta == 0.25)]
    t = g.groupby(["region_case", "instance_id"]).hit.agg(["sum", "count"]).reset_index()
    t["seeds hitting optimum"] = t["sum"].astype(int).astype(str) + "/" + t["count"].astype(str)
    return t[["region_case", "instance_id", "seeds hitting optimum"]]


def model_table(s):
    m = s[s.part == "model"]
    base = m[(m.param == "T_mult") & (m.value == "1.0")]
    rows = []
    for param, default in DEFAULTS.items():
        p = m[m.param == param]
        if param != "T_mult":
            p = pd.concat([p, base.assign(value=str(default))])
        for v, g in p.groupby("value", sort=False):
            gu = g[g.method == "gurobi"]
            opt = gu[gu.status == "OPTIMAL"]
            row = {"parameter": param, "value": v + (" (default)" if v == str(default) else ""),
                   "feasible": f"{len(opt)}/{len(gu)}",
                   "optimum: 2T viol.": f"{opt.f1.astype(float).mean():.2f}" if len(opt) else "-",
                   "overtime": f"{opt.f2.astype(float).mean():.2f}" if len(opt) else "-",
                   "extra moves": f"{opt.f3.astype(float).mean():.2f}" if len(opt) else "-",
                   "coverage": f"{opt.f4.astype(float).mean():.3f}" if len(opt) else "-"}
            for meth in ("grasp", "p2_greedy", "do_nothing"):
                h = g[(g.method == meth)].hit.dropna()
                row[f"{meth} = opt"] = f"{100 * h.mean():.0f}%" if len(h) else "-"
            row["GRASP median s"] = f"{g[g.method == 'grasp'].runtime_s.median():.2f}" if len(opt) else "-"
            rows.append(row)
    t = pd.DataFrame(rows)
    return t


def main():
    raw = pd.read_csv(RESULTS / "sensitivity_runs.csv", dtype={"value": str})
    s = score(raw)
    s.to_csv(RESULTS / "sensitivity_scored.csv", index=False)
    bad = s[s.first_goal_lost < 0]
    invalid = s[s.valid.notna() & (s.valid.astype(str) != "True")]
    md = ["# Sensitivity summary (sensitivity_runs.csv)", "",
          f"15 instances, 16 ambulances, 2 sleeping bases, seeds 0-2 per region (Madrid, Edmonton, Fez 1-3). "
          f"{len(raw)} runs. Invalid plans: {len(invalid)}. Rows better than a proven optimum: {len(bad)}. "
          "Reference = Gurobi's proven optimum for the same instance and parameter setting. "
          "Runs were in parallel (4 at a time), so runtimes are for comparison only.", "",
          "## A. GRASP: beta and random seed", "",
          "beta = share of the candidate list GRASP may pick from at random (0 = always the best, greedy). "
          "100 iterations, 60 s cap; 'after N it.' = the same run read at iteration N.", "",
          beta_table(s).to_markdown(index=False), "",
          "### Seeds at beta = 0.25 (benchmark setting)", "", seed_table(s).to_markdown(index=False), "",
          "## B. Model parameters, one at a time", "",
          "T: response limit (x the region's base T; T2 = 2T moves with it). q: chance an ambulance is busy. "
          "alpha: reliability of the 2T rule. M: moves allowed before goal 3 counts. capacity: same capacity "
          "at every base ('default' = the region's own). 'optimum' columns = mean goal values of Gurobi's "
          "optimal plan; '= opt' = share of instances where the method finds it.", "",
          model_table(s).to_markdown(index=False), ""]
    (RESULTS / "sensitivity_summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
