# Person 2: GRASP heuristic (3-minute presentation script)

About 400 words, so about 3 minutes at a calm pace. Three slides.
**Bold** = say it with emphasis. *[Slide]* = when to change slide.

---

## Slide 1: Why a heuristic, and what GRASP is (0:00 to 0:45)

*[Slide 1: title "GRASP for Model R", plus a simple loop drawing: Construct → Local search → Keep best → repeat]*

> Thank you. My part is the **heuristic** that solves Model R.
>
> Gurobi can solve Model R exactly, but the number of possible plans grows very fast:
> with 20 ambulances and 18 bases there are up to 18 to the power 20 ways to assign them.
> So we built a heuristic that finds a **very good plan quickly**, without needing a solver.
>
> We chose **GRASP**. It repeats two steps many times and keeps the best plan:
> first it **builds** a plan, then it **improves** it.

## Slide 2: How our GRASP works (0:45 to 1:45)

*[Slide 2: three boxes: 1. Construction (RCL, β), 2. Local search (MOVE, SWAP), 3. Compare by goal order f1 → f2 → f3 → f4]*

> **Step one, construction.** We place the ambulances one at a time.
> At each step we score every possible "ambulance to base" choice,
> keep the best ones in a short list, the **restricted candidate list**, and pick one at random.
> The parameter **beta** sets the length of the list: zero is pure greedy, one is pure random.
> We call it beta because alpha is already the reliability in Model R.
>
> One design choice: Model R has **four goals in strict order**, so a choice has no single score.
> That is why our list keeps the **top k** choices, ranked by the goals in order,
> instead of the usual "within some percent of the best".
>
> **Step two, local search.** We try two small changes: **move** one ambulance to another base,
> or **swap** the bases of two ambulances. We keep a change only if it makes the plan better,
> and stop when nothing helps.
>
> The plan is **always valid**, because we only ever use awake bases with free space.

## Slide 3: Results (1:45 to 2:45)

*[Slide 3: left, the plot "quality vs iterations" (person2/experiment/results/quality_vs_iterations.png); right, a big number "195 / 200"]*

> First, we checked it is correct: on small instances our scores match Gurobi exactly,
> and we have 49 automatic tests.
>
> Second, we tested beta. **Greedy, beta zero, never improves**: it builds the same plan every time.
> With a little randomness, **more iterations keep helping**.
> **Beta 0.25** was the best: it found the optimum in **100 percent** of the small runs.
>
> Third, on the team's **200 official scenarios**, GRASP found Gurobi's optimal plan in **195**.
> In three of the five misses the coverage differs by less than 0.01 percent.

## Closing (2:45 to 3:00)

> One honest limit: in one case GRASP keeps one extra move, because fixing it needs
> three ambulances to change at once, and our moves only change one or two.
> Also, at these sizes Gurobi is faster; a heuristic pays off on **bigger** problems.
>
> Now [name of Person 4] will show the full experimental results.

---

## If they ask...

- **Why GRASP and not another method?** It is simple, it handles the strict goal order naturally
  (we just compare plans goal by goal), and every plan it builds is valid.
- **Why β = 0.25?** It reached the optimum in all small runs and had the smallest worst-case loss
  on the medium instances. β = 0 gets stuck; large β gives too many bad starting plans.
- **How many iterations?** 50 are enough on small instances; on medium ones quality was still
  improving at 100, so more iterations or a time limit help.
- **How fast?** Under 1 second per official scenario; about 4 to 13 seconds for 100 iterations
  on the medium instances (18 to 22 ambulances).
- **How could it be improved?** A move that changes three ambulances at once (a chain), which would
  fix the case with one extra move.
- **Why not one weighted objective?** The goals have very different sizes (penalties around 10 000
  versus coverage around 0.00001), so the weights would be fragile; comparing goal by goal is exact.
