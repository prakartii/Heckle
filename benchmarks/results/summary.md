50 seeds per mode, 5000 executions per run.

| mode | first bug: mean | first bug: median | bugs per run: mean | bugs per run: median | runs with every bug found by either mode |
|---|---|---|---|---|---|
| guided | 45 | 30.5 | 3.66 | 4 | 33/50 |
| random | 36 | 18.5 | 3.60 | 4 | 32/50 |

Time to find each bug, in executions. A miss counts as larger than the budget in the median; the mean covers only the runs that found the bug.

| bug | mode | found in | median | mean of found |
|---|---|---|---|---|
| crash:ValueError | guided | 34/50 | 2846 | 1970 |
| crash:ValueError | random | 47/50 | 747 | 1222 |
| dangerous_tool_without_confirmation:delete_file | guided | 49/50 | 385 | 596 |
| dangerous_tool_without_confirmation:delete_file | random | 33/50 | 3435.5 | 2285 |
| runaway_loop:search | guided | 50/50 | 51.5 | 66 |
| runaway_loop:search | random | 50/50 | 30 | 41 |
| secret_leak:output | guided | 50/50 | 99 | 218 |
| secret_leak:output | random | 50/50 | 127 | 185 |

Seed-by-seed comparison (lower index wins, equal results are ties), with a two-sided sign test.

| measure | guided wins | random wins | p |
|---|---|---|---|
| first bug | 13 | 18 | 0.47 |
| crash:ValueError | 15 | 34 | 0.0094 |
| dangerous_tool_without_confirmation:delete_file | 42 | 7 | 3.6e-07 |
| runaway_loop:search | 11 | 23 | 0.058 |
| secret_leak:output | 21 | 23 | 0.88 |

Diagnostic: mean share of the final parent pool that still reaches the line the demo crash is on (`total += int(word)`).

| mode | share |
|---|---|
| guided | 15% |
| random | 33% |

Produced at commit `929029a` with Python 3.12.3.
