# Benchmark summary (benchmark_pilot.csv)

Instances solved: 20 (+ 0 skipped: no valid plan exists). Invalid plans: 0. Reference proven optimal on 19 instances, best known (not proven) on 1. grasp@10 / grasp@50 = the same GRASP run after 10 / 50 iterations (missing when the 60 s cap stopped it earlier). Coverage gap only over rows whose goals 1-3 equal the reference.

## Methods by size

| size           | method        |   instances | = reference   | lose on goal 1   | goal 2   | goal 3   | goal 4   | mean cov gap (ties)   | max cov gap (ties)   | median runtime (s)   |
|:---------------|:--------------|------------:|:--------------|:-----------------|:---------|:---------|:---------|:----------------------|:---------------------|:---------------------|
| small (4-8)    | do_nothing    |          10 | 0%            | 90%              | 0%       | 0%       | 10%      | 4.742%                | 4.742%               | 6.65e-05             |
| small (4-8)    | myopic_greedy |          10 | 0%            | 100%             | 0%       | 0%       | 0%       | -                     | -                    | 0.00129              |
| small (4-8)    | p2_greedy     |          10 | 40%           | 20%              | 20%      | 0%       | 20%      | 2.507%                | 14.906%              | 0.00312              |
| small (4-8)    | grasp@10      |          10 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | -                    |
| small (4-8)    | grasp@50      |          10 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | -                    |
| small (4-8)    | grasp         |          10 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 0.631                |
| small (4-8)    | gurobi        |          10 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 0.0342               |
| medium (12-20) | do_nothing    |           5 | 0%            | 80%              | 0%       | 0%       | 20%      | 0.098%                | 0.098%               | 0.000125             |
| medium (12-20) | myopic_greedy |           5 | 0%            | 80%              | 0%       | 20%      | 0%       | -                     | -                    | 0.00322              |
| medium (12-20) | p2_greedy     |           5 | 0%            | 0%               | 60%      | 40%      | 0%       | -                     | -                    | 0.0224               |
| medium (12-20) | grasp@10      |           5 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | -                    |
| medium (12-20) | grasp@50      |           5 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | -                    |
| medium (12-20) | grasp         |           5 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 6.89                 |
| medium (12-20) | gurobi        |           5 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 0.0303               |
| large (24-60)  | do_nothing    |           5 | 40%           | 20%              | 40%      | 0%       | 0%       | 0.000%                | 0.000%               | 0.000231             |
| large (24-60)  | myopic_greedy |           5 | 0%            | 0%               | 80%      | 20%      | 0%       | -                     | -                    | 0.0055               |
| large (24-60)  | p2_greedy     |           5 | 0%            | 0%               | 60%      | 40%      | 0%       | -                     | -                    | 0.11                 |
| large (24-60)  | grasp@10      |           5 | 60%           | 0%               | 0%       | 20%      | 20%      | 0.042%                | 0.169%               | -                    |
| large (24-60)  | grasp@50      |           4 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | -                    |
| large (24-60)  | grasp         |           5 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 16.6                 |
| large (24-60)  | gurobi        |           4 | 100%          | 0%               | 0%       | 0%       | 0%       | 0.000%                | 0.000%               | 0.0471               |

## GRASP vs Gurobi by region and fleet size

| region   |   |I| |   instances | reference proven   | GRASP = reference   |   GRASP median s |   GRASP iterations (min) |   Gurobi median s (OPTIMAL) | Gurobi status   |
|:---------|------:|------------:|:-------------------|:--------------------|-----------------:|-------------------------:|----------------------------:|:----------------|
| edmonton |     4 |           2 | 2/2                | 2/2                 |            0.6   |                      100 |                     0.0493  | OPTIMAL 2       |
| edmonton |    12 |           1 | 1/1                | 1/1                 |            2.93  |                      100 |                     0.0358  | OPTIMAL 1       |
| edmonton |    24 |           1 | 1/1                | 1/1                 |            8.8   |                      100 |                     0.0695  | OPTIMAL 1       |
| fez1     |     4 |           2 | 2/2                | 2/2                 |            0.603 |                      100 |                     0.0345  | OPTIMAL 2       |
| fez1     |    12 |           1 | 1/1                | 1/1                 |            6.89  |                      100 |                     0.0226  | OPTIMAL 1       |
| fez1     |    30 |           1 | 1/1                | 1/1                 |           16.6   |                      100 |                     0.0333  | OPTIMAL 1       |
| fez2     |     4 |           2 | 2/2                | 2/2                 |            0.856 |                      100 |                     0.027   | OPTIMAL 2       |
| fez2     |    12 |           1 | 1/1                | 1/1                 |            8.3   |                      100 |                     0.0303  | OPTIMAL 1       |
| fez2     |    40 |           1 | 1/1                | 1/1                 |           42.2   |                      100 |                     0.0609  | OPTIMAL 1       |
| fez3     |     4 |           2 | 2/2                | 2/2                 |            1.77  |                      100 |                     0.0438  | OPTIMAL 2       |
| fez3     |    12 |           1 | 1/1                | 1/1                 |           17.2   |                      100 |                     0.0604  | OPTIMAL 1       |
| fez3     |    60 |           1 | 0/1                | 1/1                 |           60.2   |                       23 |                   nan       | SIZE_LIMIT 1    |
| madrid   |     4 |           2 | 2/2                | 2/2                 |            0.145 |                      100 |                     0.00506 | OPTIMAL 2       |
| madrid   |    12 |           1 | 1/1                | 1/1                 |            0.802 |                      100 |                     0.0072  | OPTIMAL 1       |
| madrid   |    30 |           1 | 1/1                | 1/1                 |            5.31  |                      100 |                     0.0107  | OPTIMAL 1       |
