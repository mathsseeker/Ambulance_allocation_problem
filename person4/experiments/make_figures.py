"""Phase 5: presentation figures (PNG, sized for the deck's graph box, 8.6 x 4.9 in, 16:9 slides).

Benchmark figures come from results/benchmark_scored.csv (summarize.py),
sensitivity figures from results/sensitivity_scored.csv (summarize_sensitivity.py).

Run from the repo folder:
    .venv/bin/python person4/experiments/make_figures.py
Output: person4/results/figures/*.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
import pandas as pd                                 # noqa: E402
from matplotlib import font_manager                 # noqa: E402

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIG = RESULTS / "figures"
SIZE = (8.6, 4.9)            # the deck's graph placeholder (inches)
DPI = 220

# Categorical palette (validated: CVD-safe adjacent pairs; light colours get direct labels).
METHODS = ["do_nothing", "myopic_greedy", "p2_greedy", "grasp", "gurobi"]
LABEL = {"do_nothing": "Do nothing", "myopic_greedy": "Myopic greedy", "p2_greedy": "Constructive greedy",
         "grasp": "GRASP", "gurobi": "Gurobi (exact)"}
COLOR = {"do_nothing": "#ee7fac", "myopic_greedy": "#f2a600", "p2_greedy": "#00b894",
         "grasp": "#257de0", "gurobi": "#f47230"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SIZES = ["small (4-8)", "medium (12-20)", "large (24-60)"]
SIZE_LABEL = {"small (4-8)": "Small\n4–8 ambulances", "medium (12-20)": "Medium\n12–20 ambulances",
              "large (24-60)": "Large\n24–60 ambulances"}


def style():
    names = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({
        "font.family": "Carlito" if "Carlito" in names else "DejaVu Sans",   # Carlito = Calibri metrics
        "font.size": 12, "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": INK2, "axes.edgecolor": "#bbbbbb", "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "text.color": INK,
        "legend.frameon": False, "figure.dpi": DPI, "savefig.dpi": DPI, "lines.linewidth": 2,
    })


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, bbox_inches="tight", pad_inches=0.12, facecolor="white")
    plt.close(fig)
    print("wrote", FIG / name)


def note(fig, text):
    fig.text(0.01, -0.01, text, ha="left", va="top", fontsize=9.5, color=INK2)


# ---------------------------------------------------------------- benchmark figures
def fig_hit_rate(s, raw):
    """Slide 17: share of instances where each method returns the optimum (or best known plan)."""
    fig, ax = plt.subplots(figsize=SIZE)
    x = np.arange(len(SIZES))
    w = 0.16
    for k, m in enumerate(METHODS):
        vals, labels = [], []
        for size in SIZES:
            if m == "gurobi":     # Gurobi: share of ALL instances it PROVED optimal (SIZE_LIMIT counts as a miss)
                g = raw[(raw.method == "gurobi") & (raw["size"] == size)]
                vals.append(100 * (g.status == "OPTIMAL").mean())
            else:
                g = s[(s.method == m) & (s["size"] == size)]
                vals.append(100 * (g.first_goal_lost == 0).mean())
        bars = ax.bar(x + (k - 2) * w, vals, w * 0.88, color=COLOR[m], label=LABEL[m], zorder=3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.0f}", ha="center", va="bottom",
                    fontsize=10, color=INK, fontweight="bold" if m in ("grasp", "gurobi") else "normal")
    ax.set_xticks(x, [SIZE_LABEL[z] for z in SIZES])
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 25))
    ax.set_ylabel("instances solved to the best plan (%)")
    ax.set_title("GRASP matches the best plan on 84–98% of instances", pad=34)
    ax.legend(ncol=5, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=11, handlelength=1, columnspacing=1.2,
              borderaxespad=0.2)
    n = raw.groupby("size").instance_id.nunique()
    note(fig, f"Instances: small {n[SIZES[0]]}, medium {n[SIZES[1]]}, large {n[SIZES[2]]}. Best plan = proven optimum, "
              "or best known plan on 25 large Fez case-3 instances\nthe free Gurobi licence cannot solve "
              "(these count as a miss for Gurobi). Heuristic bars = same plan as the reference on all four goals.")
    save(fig, "fig1_hit_rate_by_size.png")


def fig_first_goal_lost(s):
    """Backup for slide 17: where each method falls behind (lexicographic: no single gap)."""
    cats = [(0, "Best plan", "#257de0"), (4, "Worse coverage", "#fcd5b5"), (3, "Extra moves", "#f9a66c"),
            (2, "Overtime", "#e8702a"), (1, "2T safety net", "#a63d00")]
    meths = METHODS[:4]
    fig, axes = plt.subplots(1, 3, figsize=SIZE, sharey=True)
    for ax, size in zip(axes, SIZES):
        left = np.zeros(len(meths))
        for code, lab, col in cats:
            v = np.array([100 * (s[(s.method == m) & (s["size"] == size)].first_goal_lost == code).mean() for m in meths])
            ax.barh(range(len(meths)), v, left=left, color=col, label=lab, height=0.66,
                    edgecolor="white", linewidth=1.5, zorder=3)
            for i, (l, vi) in enumerate(zip(left, v)):
                if vi >= 9:
                    ax.text(l + vi / 2, i, f"{vi:.0f}", ha="center", va="center", fontsize=9.5,
                            color="white" if code in (0, 1, 2) else INK)
            left += v
        ax.set_title(SIZE_LABEL[size].replace("\n", " · "), fontsize=12)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.grid(axis="x", color=GRID)
        ax.grid(axis="y", visible=False)
        ax.invert_yaxis()
    axes[0].set_yticks(range(len(meths)), [LABEL[m] for m in meths])
    axes[1].set_xlabel("share of instances (%)")
    fig.suptitle("Where each method first falls behind the best plan", x=0.01, ha="left",
                 fontsize=15, fontweight="bold", y=1.02)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=5, loc="lower center", bbox_to_anchor=(0.5, -0.1), fontsize=11, handlelength=1)
    note(fig, "\n\nGoals in priority order: 2T safety net > overtime > extra moves > coverage. "
              "A plan is ranked by the first goal on which it is worse.")
    save(fig, "fig2_first_goal_lost.png")


def fig_runtime(raw):
    """Slide 18: runtime of GRASP vs Gurobi by fleet size (median, with 25-75% band), log scale."""
    fig, ax = plt.subplots(figsize=SIZE)
    for m, lab in (("grasp", "GRASP (100 iterations, 60 s cap)"), ("gurobi", "Gurobi (proven optimum)")):
        g = raw[(raw.method == m) & ((raw.status == "OPTIMAL") if m == "gurobi" else True)]
        q = g.groupby("n_ambulances").runtime_s.quantile([0.25, 0.5, 0.75]).unstack()
        ax.fill_between(q.index, q[0.25], q[0.75], color=COLOR[m], alpha=0.18, linewidth=0)
        ax.plot(q.index, q[0.5], color=COLOR[m], marker="o", markersize=7, label=lab,
                markeredgecolor="white", markeredgewidth=1.5, zorder=3)
        last = q.index.max()
        ax.annotate(f"{q.loc[last, 0.5]:.2g} s", (last, q.loc[last, 0.5]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=11, color=INK, fontweight="bold")
    ax.axhline(60, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(24, 72, "60 s time cap", color=INK2, fontsize=10)
    sl = raw[(raw.method == "gurobi") & (raw.status == "SIZE_LIMIT")].n_ambulances
    ax.axvspan(sl.min() - 1, 61, color="#efefef", zorder=0)
    ax.text(sl.min(), 0.0015, "Fez case 3 only: the free\nGurobi licence is too small\n(5 of 10 at 40, all at 50–60)", fontsize=10, color=INK2)
    ax.set_yscale("log")
    ax.set_ylim(0.001, 200)
    ax.set_xlim(2, 66)
    ax.set_xticks([4, 8, 12, 16, 20, 24, 30, 40, 50, 60])
    ax.set_yticks([0.01, 0.1, 1, 10, 60], ["0.01 s", "0.1 s", "1 s", "10 s", "60 s"])
    ax.set_xlabel("fleet size (ambulances)")
    ax.set_ylabel("runtime (median, log scale)")
    ax.set_title("Gurobi answers in about 0.05 s; GRASP needs 1–60 s")
    ax.legend(loc="lower left", fontsize=11)
    note(fig, "Line = median over all regions at that fleet size; band = middle 50% of instances. "
              "Same 4-core cloud machine for both methods.")
    save(fig, "fig3_runtime_grasp_vs_gurobi.png")


def fig_iterations(s):
    """Slide 18 (backup): GRASP quality after 10 / 50 / 100 iterations, on the SAME instances at every point."""
    fig, ax = plt.subplots(figsize=SIZE)
    cols = {"small (4-8)": "#00b894", "medium (12-20)": "#257de0", "large (24-60)": "#f47230"}
    have50 = set(s[s.method == "grasp@50"].instance_id)       # runs that reached iteration 50 within 60 s
    offset = {"small (4-8)": 9, "medium (12-20)": 9, "large (24-60)": -18}
    for size in SIZES:
        sub = s[(s["size"] == size) & s.instance_id.isin(have50)]
        vals = [100 * (sub[sub.method == m].first_goal_lost == 0).mean() for m in ("grasp@10", "grasp@50", "grasp")]
        n = sub.instance_id.nunique()
        ax.plot([10, 50, 100], vals, marker="o", markersize=8, color=cols[size], markeredgecolor="white",
                markeredgewidth=1.5, label=SIZE_LABEL[size].replace("\n", ", ") + f" ({n} instances)")
        for xi, v in zip([10, 50, 100], vals):
            ax.annotate(f"{v:.0f}%", (xi, v), xytext=(0, offset[size]), textcoords="offset points", ha="center",
                        fontsize=10.5)
    ax.set_xticks([10, 50, 100])
    ax.set_xlim(0, 110)
    ax.set_ylim(50, 105)
    ax.set_xlabel("GRASP iterations")
    ax.set_ylabel("instances solved to the best plan (%)")
    ax.set_title("Most of GRASP's quality comes in the first 50 iterations")
    ax.legend(loc="lower right", fontsize=11)
    note(fig, "Same runs, read at iteration 10, 50 and 100 (the first N iterations of a run are an N-iteration run). "
              "Only runs that reached\niteration 50 within the 60 s cap, so every point uses the same instances "
              "(32 large Fez runs stopped earlier).")
    save(fig, "fig4_grasp_quality_vs_iterations.png")


def fig_grasp_gap(s):
    """Slide 19 / 18: how far GRASP is from the best plan when it is not equal."""
    g = s[s.method == "grasp"].copy()
    gap = g.cov_gap_pct.clip(lower=0)
    bucket = np.select(
        [g.first_goal_lost == 0, (g.first_goal_lost == 4) & (gap < 0.1), (g.first_goal_lost == 4) & (gap < 1),
         g.first_goal_lost == 4, g.first_goal_lost == 3],
        ["equal", "<0.1", "0.1-1", ">1", "moves"], "other")
    g["bucket"] = bucket
    cats = [("equal", "Same plan quality", "#257de0"), ("<0.1", "Coverage < 0.1% lower", "#fcd5b5"),
            ("0.1-1", "Coverage 0.1–1% lower", "#f9a66c"), (">1", "Coverage > 1% lower", "#e8702a"),
            ("moves", "1–3 extra moves", "#a63d00")]
    fig, ax = plt.subplots(figsize=SIZE)
    left = np.zeros(len(SIZES))
    for code, lab, col in cats:
        v = np.array([100 * (g[g["size"] == z].bucket == code).mean() for z in SIZES])
        ax.barh(range(len(SIZES)), v, left=left, color=col, height=0.6, label=lab, edgecolor="white",
                linewidth=1.5, zorder=3)
        for i, (l, vi) in enumerate(zip(left, v)):
            if vi >= 3:
                ax.text(l + vi / 2, i, f"{vi:.0f}", ha="center", va="center", fontsize=10.5,
                        color="white" if code in ("equal", "moves", ">1") else INK)
        left += v
    ax.set_yticks(range(len(SIZES)), [SIZE_LABEL[z].replace("\n", "\n") for z in SIZES])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of instances (%)")
    ax.grid(axis="x", color=GRID)
    ax.grid(axis="y", visible=False)
    ax.set_title("When GRASP misses, it misses by a little", pad=58)
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=11, handlelength=1, borderaxespad=0.2)
    ties = g[g.first_goal_lost.isin([0, 4])].groupby("size").cov_gap_pct.mean()
    note(fig, "GRASP never loses on the 2T safety net or on overtime. Mean coverage gap when goals 1–3 tie: "
              f"small {ties[SIZES[0]]:.3f}%, medium {ties[SIZES[1]]:.2f}%, large {ties[SIZES[2]]:.2f}%.")
    save(fig, "fig5_grasp_gap_to_best.png")


# ---------------------------------------------------------------- sensitivity figures
def fig_beta(sens):
    a = sens[(sens.part == "grasp") & (sens.method == "grasp")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=SIZE)
    per_seed = a.groupby(["beta", "grasp_seed"]).hit.mean().mul(100).unstack()
    betas = per_seed.index.values
    mean = per_seed.mean(axis=1)
    ax1.fill_between(betas, per_seed.min(axis=1), per_seed.max(axis=1), color=COLOR["grasp"], alpha=0.18, linewidth=0,
                     label="range over 5 seeds")
    ax1.plot(betas, mean, color=COLOR["grasp"], marker="o", markersize=7, markeredgecolor="white",
             markeredgewidth=1.5, label="mean over seeds")
    for b, v in zip(betas, mean):
        ax1.annotate(f"{v:.0f}", (b, v), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
    ax1.axvline(0.25, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
    ax1.text(0.27, 3, "used in\nbenchmark", fontsize=9.5, color=INK2)
    ax1.set_ylim(0, 110)
    ax1.set_xlabel("β (0 = pure greedy, 1 = pure random)")
    ax1.set_ylabel("instances solved to the optimum (%)")
    ax1.set_title("Quality", fontsize=13)
    ax1.legend(loc="lower right", fontsize=10)
    rt = a.groupby("beta").runtime_s.median()
    ax2.plot(rt.index, rt.values, color=COLOR["grasp"], marker="o", markersize=7, markeredgecolor="white",
             markeredgewidth=1.5)
    for b, v in rt.items():
        ax2.annotate(f"{v:.1f}", (b, v), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
    ax2.set_ylim(0, rt.max() * 1.3)
    ax2.set_xlabel("β")
    ax2.set_ylabel("median runtime (s)")
    ax2.set_title("Runtime", fontsize=13)
    fig.suptitle("Any randomness helps GRASP; the exact β and the seed barely matter",
                 x=0.01, ha="left", fontsize=15, fontweight="bold", y=0.995)
    n = a.instance_id.nunique()
    note(fig, f"{n} instances with 16 ambulances (3 per region: Madrid, Edmonton, Fez cases 1–3), Gurobi proves the "
              "optimum on all. 100 iterations, 60 s cap.\nβ = 0 is deterministic, so it is run once.")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig6_sensitivity_grasp_beta_seeds.png")


PARAM_TITLE = {"T_mult": "Limit T (× base)", "q": "Busy probability q", "alpha": "Reliability α",
               "M": "Free moves M", "capacity": "Base capacity"}


def _xlabels(param, vals):
    if param == "T_mult":
        return [f"{float(v):g}" for v in vals]
    if param == "capacity":
        return ["own" if v == "default" else str(v) for v in vals]
    return [f"{float(v):g}" for v in vals]


def model_series(sens, param):
    m = sens[sens.part == "model"]
    base = m[(m.param == "T_mult") & (m.value.astype(str) == "1.0")]
    p = m[m.param == param] if param == "T_mult" else pd.concat([m[m.param == param], base.assign(param=param, value="__default__")])
    from summarize_sensitivity import DEFAULTS
    p = p.copy()
    p["v"] = p.value.where(p.value != "__default__", str(DEFAULTS[param]))
    order = {"T_mult": ["0.5", "0.75", "1.0", "1.25", "1.5"], "q": ["0.1", "0.2", "0.3", "0.4", "0.5"],
             "alpha": ["0.9", "0.95", "0.97", "0.99"], "M": ["0", "1", "2", "3", "4"],
             "capacity": ["1", "2", "3", "4", "default"]}[param]
    p["v"] = p.v.astype(str)
    return p, order


def fig_model_grasp(sens):
    params = ["T_mult", "q", "alpha", "M", "capacity"]
    fig, axes = plt.subplots(1, 5, figsize=SIZE, sharey=True)
    for ax, param in zip(axes, params):
        p, order = model_series(sens, param)
        for meth in ("grasp", "p2_greedy"):
            vals, feas = [], []
            for v in order:
                g = p[(p.v == v) & (p.method == meth) & p.hit.notna()]
                vals.append(100 * g.hit.mean() if len(g) else np.nan)
            ax.plot(range(len(order)), vals, color=COLOR[meth], marker="o", markersize=6, markeredgecolor="white",
                    markeredgewidth=1.2, label=LABEL[meth])
            if meth == "grasp":
                for i, v in enumerate(vals):
                    if not np.isnan(v):
                        ax.annotate(f"{v:.0f}", (i, v), xytext=(0, 7), textcoords="offset points", ha="center",
                                    fontsize=9)
        dflt = order.index("default" if param == "capacity" else str({"T_mult": 1.0, "q": 0.3, "alpha": 0.97, "M": 2}[param]))
        ax.axvspan(dflt - 0.35, dflt + 0.35, color="#efefef", zorder=0)
        ax.set_xticks(range(len(order)), _xlabels(param, order), fontsize=10)
        ax.set_xlim(-0.5, len(order) - 0.5)
        ax.set_title(PARAM_TITLE[param], fontsize=12)
        ax.set_ylim(0, 112)
    axes[0].set_ylabel("instances solved to the optimum (%)")
    fig.suptitle("GRASP stays near-optimal when the model's rules change", x=0.01, ha="left",
                 fontsize=15, fontweight="bold", y=0.995)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.08), fontsize=11)
    note(fig, "\n\nOne parameter changed at a time; grey = default. Same 15 instances (16 ambulances) as the β test, scored "
              "against Gurobi's proven optimum.\nCapacity 'own' = each region's real base capacities. Capacity 1 and 2: "
              "only the 9 and 12 instances that still have a valid plan.")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig7_sensitivity_model_grasp.png")


def fig_model_optimum(sens):
    """How the OPTIMAL plan itself reacts (Gurobi): goals 1 and 3 (counts) on top, coverage below."""
    params = ["T_mult", "q", "alpha", "M", "capacity"]
    counts = [("f1", "2T violations (goal 1)", "#a63d00"), ("f3", "extra moves (goal 3)", "#00b894")]
    fig, axes = plt.subplots(2, 5, figsize=SIZE, sharey="row", sharex="col",
                             gridspec_kw={"height_ratios": [1.25, 1]})
    for c, param in enumerate(params):
        p, order = model_series(sens, param)
        g = p[(p.method == "gurobi")]
        # only instances that have a valid plan at EVERY value of this parameter, so the means are comparable
        ok = g.groupby("instance_id").status.apply(lambda x: (x == "OPTIMAL").all())
        g = g[g.instance_id.isin(ok[ok].index)]
        for col, lab, colr in counts:
            vals = [g[g.v == v][col].astype(float).mean() for v in order]
            axes[0, c].plot(range(len(order)), vals, color=colr, marker="o", markersize=6, markeredgecolor="white",
                            markeredgewidth=1.2, label=lab)
        cov = [100 * g[g.v == v].f4.astype(float).mean() for v in order]
        axes[1, c].plot(range(len(order)), cov, color=COLOR["grasp"], marker="o", markersize=6,
                        markeredgecolor="white", markeredgewidth=1.2, label="expected coverage (goal 4)")
        dflt = order.index("default" if param == "capacity" else str({"T_mult": 1.0, "q": 0.3, "alpha": 0.97, "M": 2}[param]))
        for r in (0, 1):
            axes[r, c].axvspan(dflt - 0.35, dflt + 0.35, color="#efefef", zorder=0)
            axes[r, c].set_xlim(-0.5, len(order) - 0.5)
        axes[1, c].set_xticks(range(len(order)), _xlabels(param, order), fontsize=10)
        title = PARAM_TITLE[param] + (f"\n({ok.sum()} instances)" if ok.sum() < len(ok) else "")
        axes[0, c].set_title(title, fontsize=12)
    axes[0, 0].set_ylabel("mean count")
    axes[1, 0].set_ylabel("coverage (%)")
    fig.suptitle("How the optimal plan changes when the rules change", x=0.01, ha="left",
                 fontsize=15, fontweight="bold", y=0.995)
    h1, l1 = axes[0, 0].get_legend_handles_labels()
    h2, l2 = axes[1, 0].get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.08), fontsize=11)
    note(fig, "\n\nGurobi's proven optimum, mean over the same 15 instances; one parameter changed at a time, grey = default. "
              "Capacity: only the\ninstances that have a valid plan at every capacity. Overtime (goal 2) is in "
              "sensitivity_summary.md.")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig8_sensitivity_model_optimum.png")


def main():
    style()
    s = pd.read_csv(RESULTS / "benchmark_scored.csv")
    raw = pd.read_csv(RESULTS / "benchmark_runs.csv")
    raw = raw[raw.method != "instance"].copy()
    import summarize
    raw["size"] = raw.n_ambulances.map(summarize.size_bucket)
    fig_hit_rate(s, raw)
    fig_first_goal_lost(s)
    fig_runtime(raw)
    fig_iterations(s)
    fig_grasp_gap(s)
    sp = RESULTS / "sensitivity_scored.csv"
    if sp.exists():
        sens = pd.read_csv(sp, dtype={"value": str})
        fig_beta(sens)
        fig_model_grasp(sens)
        fig_model_optimum(sens)
    else:
        print("no sensitivity_scored.csv yet: run run_sensitivity.py and summarize_sensitivity.py first")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
