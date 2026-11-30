# Sensitivity summary (sensitivity_runs.csv)

15 instances, 16 ambulances, 2 sleeping bases, seeds 0-2 per region (Madrid, Edmonton, Fez 1-3). 1605 runs. Invalid plans: 0. Rows better than a proven optimum: 0. Reference = Gurobi's proven optimum for the same instance and parameter setting. Runs were in parallel (4 at a time), so runtimes are for comparison only.

## A. GRASP: beta and random seed

beta = share of the candidate list GRASP may pick from at random (0 = always the best, greedy). 100 iterations, 60 s cap; 'after N it.' = the same run read at iteration N.

|   beta |   runs | = optimum after 10 it.   | after 25   | after 50   | after 100   | worst / best seed   |   lose on goal 1-2 |   median runtime s |
|-------:|-------:|:-------------------------|:-----------|:-----------|:------------|:--------------------|-------------------:|-------------------:|
|   0    |     15 | 47%                      | 47%        | 47%        | 47%         | 47% / 47%           |                  2 |               4.28 |
|   0.1  |     75 | 69%                      | 85%        | 88%        | 88%         | 87% / 93%           |                  2 |               6.77 |
|   0.25 |     75 | 73%                      | 87%        | 88%        | 89%         | 87% / 93%           |                  1 |               7.14 |
|   0.5  |     75 | 72%                      | 84%        | 85%        | 88%         | 87% / 93%           |                  2 |               7.59 |
|   0.75 |     75 | 71%                      | 81%        | 88%        | 92%         | 87% / 100%          |                  0 |               7.73 |
|   1    |     75 | 71%                      | 85%        | 88%        | 89%         | 87% / 93%           |                  1 |               7.51 |

### Seeds at beta = 0.25 (benchmark setting)

| region_case   | instance_id    | seeds hitting optimum   |
|:--------------|:---------------|:------------------------|
| edmonton      | edmonton_seed0 | 5/5                     |
| edmonton      | edmonton_seed1 | 5/5                     |
| edmonton      | edmonton_seed2 | 5/5                     |
| fez1          | fez1_seed0     | 5/5                     |
| fez1          | fez1_seed1     | 5/5                     |
| fez1          | fez1_seed2     | 5/5                     |
| fez2          | fez2_seed0     | 5/5                     |
| fez2          | fez2_seed1     | 5/5                     |
| fez2          | fez2_seed2     | 5/5                     |
| fez3          | fez3_seed0     | 0/5                     |
| fez3          | fez3_seed1     | 2/5                     |
| fez3          | fez3_seed2     | 5/5                     |
| madrid        | madrid_seed0   | 5/5                     |
| madrid        | madrid_seed1   | 5/5                     |
| madrid        | madrid_seed2   | 5/5                     |

## B. Model parameters, one at a time

T: response limit (x the region's base T; T2 = 2T moves with it). q: chance an ambulance is busy. alpha: reliability of the 2T rule. M: moves allowed before goal 3 counts. capacity: same capacity at every base ('default' = the region's own). 'optimum' columns = mean goal values of Gurobi's optimal plan; '= opt' = share of instances where the method finds it.

| parameter   | value             | feasible   |   optimum: 2T viol. |   overtime |   extra moves |   coverage | grasp = opt   | p2_greedy = opt   | do_nothing = opt   |   GRASP median s |
|:------------|:------------------|:-----------|--------------------:|-----------:|--------------:|-----------:|:--------------|:------------------|:-------------------|-----------------:|
| T_mult      | 0.5               | 15/15      |                3.67 |      17.4  |          4.33 |      0.225 | 87%           | 0%                | 13%                |             5.85 |
| T_mult      | 0.75              | 15/15      |                5.47 |      15.13 |          4.27 |      0.429 | 93%           | 0%                | 7%                 |             6.88 |
| T_mult      | 1.0 (default)     | 15/15      |                4.8  |      29.07 |          4.73 |      0.553 | 93%           | 0%                | 7%                 |             7.62 |
| T_mult      | 1.25              | 15/15      |                3    |      30.87 |          4.73 |      0.61  | 87%           | 0%                | 20%                |             7.68 |
| T_mult      | 1.5               | 15/15      |                1.4  |      25.13 |          4.4  |      0.723 | 93%           | 0%                | 7%                 |             7.67 |
| q           | 0.1               | 15/15      |                4.8  |      29.07 |          4.73 |      0.623 | 93%           | 0%                | 20%                |             7.32 |
| q           | 0.2               | 15/15      |                4.8  |      29.07 |          4.73 |      0.59  | 93%           | 0%                | 20%                |             6.97 |
| q           | 0.4               | 15/15      |                4.8  |      29.07 |          4.73 |      0.513 | 93%           | 0%                | 7%                 |             7.56 |
| q           | 0.5               | 15/15      |                4.8  |      29.07 |          4.73 |      0.467 | 93%           | 0%                | 0%                 |             7.07 |
| q           | 0.3 (default)     | 15/15      |                4.8  |      29.07 |          4.73 |      0.553 | 93%           | 0%                | 7%                 |             7.62 |
| alpha       | 0.9               | 15/15      |                3.73 |      22.6  |          4.87 |      0.549 | 93%           | 0%                | 7%                 |             6.94 |
| alpha       | 0.95              | 15/15      |                3.93 |      22.6  |          4.73 |      0.555 | 87%           | 0%                | 7%                 |             7.19 |
| alpha       | 0.99              | 15/15      |                4.87 |      30.2  |          4.93 |      0.568 | 93%           | 0%                | 7%                 |             6.71 |
| alpha       | 0.97 (default)    | 15/15      |                4.8  |      29.07 |          4.73 |      0.553 | 93%           | 0%                | 7%                 |             7.62 |
| M           | 0                 | 15/15      |                4.8  |      29.07 |          6.67 |      0.553 | 93%           | 27%               | 7%                 |             7.94 |
| M           | 1                 | 15/15      |                4.8  |      29.07 |          5.67 |      0.553 | 93%           | 7%                | 7%                 |             7.6  |
| M           | 3                 | 15/15      |                4.8  |      29.07 |          3.8  |      0.553 | 93%           | 0%                | 7%                 |             7.27 |
| M           | 4                 | 15/15      |                4.8  |      29.07 |          2.87 |      0.553 | 93%           | 0%                | 7%                 |             7.08 |
| M           | 2 (default)       | 15/15      |                4.8  |      29.07 |          4.73 |      0.553 | 93%           | 0%                | 7%                 |             7.62 |
| capacity    | 1                 | 9/15       |                8    |      77.22 |          6.67 |      0.409 | 78%           | 0%                | 0%                 |             4.81 |
| capacity    | 2                 | 12/15      |                6    |      36.33 |          5    |      0.527 | 92%           | 0%                | 0%                 |             8.55 |
| capacity    | 3                 | 15/15      |                4.8  |      29.07 |          4.67 |      0.551 | 93%           | 0%                | 20%                |             7.13 |
| capacity    | 4                 | 15/15      |                4.8  |      29.07 |          4.47 |      0.551 | 93%           | 0%                | 7%                 |             7.31 |
| capacity    | default (default) | 15/15      |                4.8  |      29.07 |          4.73 |      0.553 | 93%           | 0%                | 7%                 |             7.62 |
