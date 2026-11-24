"""Score the benchmark runs against the best reference plan of each instance and write tables.

Reference of an instance:
  proven      Gurobi status OPTIMAL -> its goals are the proven Model R optimum
  best_known  otherwise the best key found by any method (NOT a proven optimum; reported as such)

For each (instance, method) row:
  first_goal_lost  0 = same key as the reference; k = first goal (1-4) on which it is worse
  cov_gap_pct      when goals 1-3 equal the reference: 100 * (f4_ref - f4) / f4_ref  (>= 0)

GRASP's quality after 10 and 50 iterations is scored as extra rows grasp@10 / grasp@50
(quality only; their runtime is not measured separately).

Input:  person4/results/benchmark_runs.csv  (or --pilot)
Output: person4/results/benchmark_scored.csv, person4/results/benchmark_summary.md
Run from the repo folder:   .venv/bin/python person4/experiments/summarize.py
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"
ORDER = ["do_nothing", "myopic_greedy", "p2_greedy", "grasp@10", "grasp@50", "grasp", "gurobi"]
TOL = 1e-5   # goal-4 values closer than this count as equal: Gurobi proves optimality only up to its
             # numerical tolerances (~1e-6). On large Madrid fleets the extra coverage of one more ambulance
             # is ~0.3^10 = 6e-6, below them, so heuristics "beat" the MIP by <= 4e-6 (49 rows, Phase 3 run).


def size_bucket(n):
    return "small (4-8)" if n <= 8 else ("medium (12-20)" if n <= 20 else "large (24-60)")


def expand_grasp(df):
    """Add grasp@10 / grasp@50 rows from the stored history columns."""
    extra = []
    for _, r in df[df.method == "grasp"].iterrows():
        for col, name in (("f_at10", "grasp@10"), ("f_at50", "grasp@50")):
            if isinstance(r[col], str) and r[col]:
                f = json.loads(r[col])
                e = r.copy()
                e["method"], e["runtime_s"] = name, np.nan
                e["f1"], e["f2"], e["f3"], e["f4"] = f
                extra.append(e)
    return pd.concat([df, pd.DataFrame(extra)], ignore_index=True) if extra else df


def first_goal_lost(r, ref):
    for g, col in enumerate(("f1", "f2", "f3"), 1):
        if r[col] != ref[col]:
            return g if r[col] > ref[col] else -g          # negative = better than reference (bug!)
    return 4 if r["f4"] < ref["f4"] - TOL else (0 if r["f4"] <= ref["f4"] + TOL else -4)


def score(df):
    df = df[df.method != "instance"].copy()
    df = df[df.f1.notna()].copy()
    for c in ("f1", "f2", "f3"):
        df[c] = df[c].astype(int)
    df = expand_grasp(df)
    out = []
    for iid, g in df.groupby("instance_id"):
        exact = g[(g.method == "gurobi") & (g.status == "OPTIMAL")]
        if len(exact):
            ref, ref_type = exact.iloc[0], "proven"
        else:
            ref = g.sort_values(["f1", "f2", "f3", "f4"], ascending=[True, True, True, False]).iloc[0]
            ref_type = "best_known"
        g = g.copy()
        g["ref_type"] = ref_type
        g["first_goal_lost"] = [first_goal_lost(r, ref) for _, r in g.iterrows()]
        tie = g.first_goal_lost.isin([0, 4])
        g["cov_gap_pct"] = np.where(tie, 100 * (ref["f4"] - g.f4) / ref["f4"], np.nan)
        out.append(g)
    s = pd.concat(out, ignore_index=True)
    s["size"] = s.n_ambulances.map(size_bucket)
    s["region_case"] = np.where(s.region == "fez", "fez" + s["case"].astype(str), s.region)
    return s


def pct(x):
    return "-" if pd.isna(x) else f"{x:.3f}%"


def method_table(s):
    rows = []
    for (size, m), g in s.groupby(["size", "method"]):
        n = len(g)
        lost = g.first_goal_lost
        rows.append({"size": size, "method": m, "instances": n,
                     "= reference": f"{100 * (lost == 0).mean():.0f}%",
                     "lose on goal 1": f"{100 * (lost == 1).mean():.0f}%",
                     "goal 2": f"{100 * (lost == 2).mean():.0f}%",
                     "goal 3": f"{100 * (lost == 3).mean():.0f}%",
                     "goal 4": f"{100 * (lost == 4).mean():.0f}%",
                     "mean cov gap (ties)": pct(g.cov_gap_pct.mean()),
                     "max cov gap (ties)": pct(g.cov_gap_pct.max()),
                     "median runtime (s)": "-" if g.runtime_s.isna().all() else f"{g.runtime_s.median():.3g}"})
    t = pd.DataFrame(rows)
    t["method"] = pd.Categorical(t.method, ORDER)
    t["size"] = pd.Categorical(t["size"], ["small (4-8)", "medium (12-20)", "large (24-60)"])
    return t.sort_values(["size", "method"])


def grasp_vs_exact_table(s, raw):
    raw = raw[raw.method == "gurobi"].copy()
    raw["region_case"] = np.where(raw.region == "fez", "fez" + raw["case"].astype(str), raw.region)
    rows = []
    for (rc, n), g in s.groupby(["region_case", "n_ambulances"]):
        gr = g[g.method == "grasp"]
        gu = raw[(raw.region_case == rc) & (raw.n_ambulances == n)]
        rows.append({"region": rc, "|I|": n, "instances": len(gr),
                     "reference proven": f"{(gr.ref_type == 'proven').sum()}/{len(gr)}",
                     "GRASP = reference": f"{(gr.first_goal_lost == 0).sum()}/{len(gr)}",
                     "GRASP median s": f"{gr.runtime_s.median():.3g}",
                     "GRASP iterations (min)": int(gr.iterations.min()),
                     "Gurobi median s (OPTIMAL)": f"{gu[gu.status == 'OPTIMAL'].runtime_s.median():.3g}",
                     "Gurobi status": ", ".join(f"{k} {v}" for k, v in gu.status.value_counts().items())})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()
    name = "benchmark_pilot" if args.pilot else "benchmark_runs"
    raw = pd.read_csv(RESULTS / f"{name}.csv")
    s = score(raw)
    bad = s[s.first_goal_lost < 0]
    if len(bad):
        print(f"WARNING: {len(bad)} rows BETTER than a proven optimum - check these:")
        print(bad[["instance_id", "method", "ref_type", "first_goal_lost"]])
    invalid = raw[(raw.method != "instance") & raw.valid.notna() & (raw.valid.astype(str) != "True")]
    tag = "pilot" if args.pilot else "scored"
    s.to_csv(RESULTS / f"benchmark_{tag}_scored.csv" if args.pilot else RESULTS / "benchmark_scored.csv", index=False)
    infeasible = (raw.method == "instance").sum()
    refs = s.groupby("instance_id").ref_type.first().value_counts()
    md = [f"# Benchmark summary ({name}.csv)", "",
          f"Instances solved: {s.instance_id.nunique()} (+ {infeasible} skipped: no valid plan exists). "
          f"Invalid plans: {len(invalid)}. Reference proven optimal on "
          f"{refs.get('proven', 0)} instances, best known (not proven) on {refs.get('best_known', 0)}. "
          "grasp@10 / grasp@50 = the same GRASP run after 10 / 50 iterations (missing when the 60 s cap "
          "stopped it earlier). Coverage gap only over rows whose goals 1-3 equal the reference.", "",
          "## Methods by size", "", method_table(s).to_markdown(index=False), "",
          "## GRASP vs Gurobi by region and fleet size", "", grasp_vs_exact_table(s, raw).to_markdown(index=False), ""]
    out = RESULTS / ("benchmark_pilot_summary.md" if args.pilot else "benchmark_summary.md")
    out.write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
