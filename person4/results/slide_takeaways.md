# Person 4 graphs and takeaways (slides 17-19)

All figures: `person4/results/figures/`, made by `person4/experiments/make_figures.py`.
"Best plan" = Gurobi's proven optimum, or the best known plan on the 25 large Fez case-3 instances
that the free Gurobi licence cannot solve. Our objective is lexicographic (2T safety net > overtime >
extra moves > coverage), so "equal to the best plan" means equal on all four goals.

## Slide 17 · Quality by method and fleet size

**Main graph: `fig1_hit_rate_by_size.png`** (backup: `fig2_first_goal_lost.png`)

1. GRASP returns the best plan on 98% of small, 91% of medium and 84% of large instances. The three
   simple baselines almost never do (19% at most).
2. The baselines fail on the most important goal. Doing nothing breaks the 2T safety net on 88% of
   small instances and the coverage-only greedy on 94%. GRASP never breaks it.
3. Gurobi proves the optimum on every instance with up to 30 ambulances. Only 25 large Fez case-3
   instances are too big for the free licence; there GRASP's plan is the best known.

Backup graph `fig2_first_goal_lost.png`, if you want a fourth point: the constructive greedy (GRASP
without randomness and local search) mostly loses on overtime or extra moves. That gap is what GRASP's
randomness and local search close.

## Slide 18 · Quality versus time

**Main graph: `fig3_runtime_grasp_vs_gurobi.png`** (second graph: `fig4_grasp_quality_vs_iterations.png`)

1. Gurobi solves every instance it can fit in about 0.05 s, almost flat in fleet size. GRASP needs
   about 1 s for 4 ambulances, about 10 s for 16, and reaches the 60 s cap from 40 ambulances.
2. On our sizes Gurobi is both faster and exact. GRASP's value is where Gurobi stops: the large
   Fez case-3 instances that the free licence cannot solve, where GRASP still returns a valid plan within 60 s.
3. Most of GRASP's quality comes early. On the same instances it finds the best plan in 92 / 71 / 79%
   (small / medium / large) of cases after 10 iterations, 98 / 89 / 86% after 50, and 98 / 91 / 87%
   after 100. Stopping at 50 iterations would roughly halve the runtime and lose very little.

## Slide 19 · Where GRASP loses, and sensitivity

**Main graph: `fig6_sensitivity_grasp_beta_seeds.png`** (alternatives: `fig5_grasp_gap_to_best.png`,
`fig7_sensitivity_model_grasp.png`, `fig8_sensitivity_model_optimum.png`)

1. When GRASP misses, it misses by a little: a coverage gap below 1%, or 1 to 3 extra moves. In the
   benchmark it never loses on the 2T safety net or on overtime (mean coverage gap on ties: 0.06%
   medium, 0.25% large).
2. Randomness is what makes GRASP work. With β = 0 (pure greedy) it finds the optimum in 47% of runs.
   With any β from 0.1 to 1 it finds it in 88-92%, so the exact β hardly matters, and β = 0.25 is a safe choice.
3. The random seed rarely changes the answer. At β = 0.25, all 5 seeds give the same result on 13 of
   15 instances. The 2 exceptions are both Fez case 3 (40 bases), the hardest region.

## Takeaways for the other figures (backup or report)

**`fig5_grasp_gap_to_best.png`: how big GRASP's misses are**
- Small: 98% equal; the other 3 instances lose by under 0.01% coverage (2) or by extra moves (1). Medium: 91% equal, 4% within 0.1-1% coverage.
- Large: 84% equal; 6% lose more than 1% coverage and 6% use 1-3 extra moves.
- No miss on goal 1 (2T) or goal 2 (overtime) in the benchmark run (seed 0).

**`fig7_sensitivity_model_grasp.png`: GRASP when the model's rules change**
- We changed T, q, α, M and the base capacity one at a time. GRASP stays at 87-93% optimal in every setting.
- The only dip is capacity 1 (78%, on the 9 instances that still have a valid plan). Very tight bases make the search harder.
- The constructive greedy is almost never optimal. It only gets better (27%) when no moves are free (M = 0).

**`fig8_sensitivity_model_optimum.png`: what the optimal plan gives up**
- A longer response limit T makes plans safer and better: coverage rises from 23% (T × 0.5) to 72% (T × 1.5),
  and 2T violations fall to 1.4. (At very small T, fewer areas can be reached within 2T at all, so fewer count as violations.)
- q only changes the coverage value (busier ambulances = less coverage). It never changes goals 1-3.
- M only moves goal 3: every extra free move removes about one "extra move". A stricter α adds
  a few 2T violations (3.7 at α = 0.90 to 4.9 at α = 0.99).

## One honest caveat (for "What we can claim" or the Q&A)

With other random seeds, GRASP lost on overtime (goal 2) in 6 of 375 runs (β > 0), all on the same
Fez case-3 instance (65 minutes of overtime against the optimum's 58). It never lost on the 2T safety net.
All 2,739 plans in the sensitivity runs were valid.
