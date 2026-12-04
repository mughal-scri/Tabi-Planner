# Phase 5 report notes

Measured on 2026-12-04 using the owner-supplied master dataset and the checked-in planner. Runtimes are single-run wall-clock measurements in seconds and vary by machine/load. The dataset remains unverified; place values are editorial estimates and windows/coordinates are approximate.

## Architecture

The program loads an offline dataset, applies the ordered expert rules once per city, then plans each day in route order. A* maximizes place value using a fractional-knapsack upper bound that ignores travel and waiting, so it stays optimistic. Greedy repeatedly chooses the feasible stop with the best value per elapsed minute as a comparison baseline. The user supplies city order; inter-city transfers shift the first day in the next city.

## Algorithm justification

| Method | Decision | Reason |
|---|---|---|
| A* | Main planner | Maximizes value with an admissible upper bound and returns an optimal daily plan within the candidate limit. |
| Greedy | Baseline | Fast comparison, but local choices can miss better combinations. |
| BFS / DFS | Not used | Uninformed ordering search grows quickly and does not prioritize value. |
| UCS | Not used | Minimizes path cost; the project maximizes collected value. |
| Hill climbing / genetic algorithms | Not used | Added complexity is unnecessary at the current dataset size. |

## E1: A* and Greedy

Day 1 was measured for all 12 cities and three age groups (36 runs). A* was at least as valuable as Greedy in all 36; maximum A* time was 0.280 s. Two multi-city routes are included below; those totals add daily plans and are not a global optimization across the entire route.

| City | Age | A* value | Greedy value | A* seconds | Greedy seconds | A* nodes |
|---|---|---:|---:|---:|---:|---:|
| tokyo | youth | 89.000 | 83.000 | 0.117 | 0.000 | 3420 |
| tokyo | adult | 76.000 | 64.000 | 0.013 | 0.000 | 509 |
| tokyo | senior | 51.000 | 51.000 | 0.009 | 0.000 | 660 |
| kyoto | youth | 99.000 | 98.000 | 0.280 | 0.000 | 10416 |
| kyoto | adult | 89.000 | 74.000 | 0.032 | 0.000 | 1249 |
| kyoto | senior | 65.000 | 64.000 | 0.009 | 0.000 | 534 |
| osaka | youth | 86.000 | 79.000 | 0.017 | 0.000 | 1142 |
| osaka | adult | 74.000 | 71.000 | 0.009 | 0.000 | 630 |
| osaka | senior | 59.000 | 51.000 | 0.002 | 0.000 | 137 |
| nara | youth | 74.000 | 73.000 | 0.012 | 0.000 | 1100 |
| nara | adult | 71.000 | 61.000 | 0.003 | 0.000 | 222 |
| nara | senior | 52.000 | 50.000 | 0.001 | 0.000 | 135 |
| hiroshima | youth | 74.000 | 65.000 | 0.010 | 0.000 | 986 |
| hiroshima | adult | 65.000 | 65.000 | 0.005 | 0.000 | 518 |
| hiroshima | senior | 50.000 | 50.000 | 0.002 | 0.000 | 292 |
| sapporo | youth | 83.000 | 83.000 | 0.022 | 0.000 | 1350 |
| sapporo | adult | 68.000 | 68.000 | 0.016 | 0.000 | 1154 |
| sapporo | senior | 60.000 | 52.000 | 0.002 | 0.000 | 130 |
| fukuoka | youth | 86.000 | 86.000 | 0.020 | 0.000 | 1650 |
| fukuoka | adult | 69.000 | 67.000 | 0.014 | 0.000 | 1350 |
| fukuoka | senior | 59.000 | 59.000 | 0.001 | 0.000 | 98 |
| yokohama | youth | 85.000 | 85.000 | 0.012 | 0.000 | 1280 |
| yokohama | adult | 72.000 | 70.000 | 0.004 | 0.000 | 497 |
| yokohama | senior | 57.000 | 52.000 | 0.001 | 0.000 | 70 |
| kanazawa | youth | 95.000 | 92.000 | 0.040 | 0.000 | 3358 |
| kanazawa | adult | 85.000 | 82.000 | 0.018 | 0.000 | 1398 |
| kanazawa | senior | 65.000 | 62.000 | 0.015 | 0.000 | 692 |
| nagoya | youth | 73.000 | 59.000 | 0.004 | 0.000 | 189 |
| nagoya | adult | 62.000 | 59.000 | 0.002 | 0.000 | 70 |
| nagoya | senior | 48.000 | 48.000 | 0.000 | 0.000 | 25 |
| nagasaki | youth | 85.000 | 75.000 | 0.041 | 0.000 | 1947 |
| nagasaki | adult | 75.000 | 65.000 | 0.015 | 0.000 | 606 |
| nagasaki | senior | 57.000 | 55.000 | 0.007 | 0.000 | 353 |
| takayama | youth | 95.000 | 80.000 | 0.010 | 0.000 | 637 |
| takayama | adult | 80.000 | 80.000 | 0.005 | 0.000 | 356 |
| takayama | senior | 63.000 | 62.000 | 0.003 | 0.000 | 234 |

| Route | A* value | Greedy value | A* seconds | Greedy seconds | A* nodes | Greedy nodes |
|---|---:|---:|---:|---:|---:|---:|
| tokyo:3 → kyoto:2 → osaka:2 | 396.000 | 380.000 | 0.084 | 0.001 | 2801 | 0 |
| sapporo:1 → yokohama:1 → tokyo:1 | 148.000 | 147.000 | 0.110 | 0.001 | 3109 | 0 |

## E2: Rules on and off

The comparison covers Tokyo and Kyoto, one to three days, and all age groups. “Off” skips R2, R3, and R4 while retaining the default age-specific day window and R5 souvenir valuation. Search still enforces opening hours in both cases. Rules-on violations (senior high-effort stops or opening-window violations) were zero in all 18 rows. Node counts did not fall in every case: the expert rules are not guaranteed to shrink this implementation’s explored states for every age/city.

| City | Age | Days | Rules on nodes | Rules off nodes | Rules on seconds | Rules off seconds | Rules on violations |
|---|---|---:|---:|---:|---:|---:|---:|
| tokyo | youth | 1 | 3420 | 3420 | 0.197 | 0.096 | 0 |
| tokyo | youth | 2 | 3885 | 3885 | 0.109 | 0.102 | 0 |
| tokyo | youth | 3 | 3947 | 3947 | 0.101 | 0.105 | 0 |
| tokyo | adult | 1 | 509 | 532 | 0.013 | 0.014 | 0 |
| tokyo | adult | 2 | 618 | 695 | 0.015 | 0.017 | 0 |
| tokyo | adult | 3 | 781 | 882 | 0.015 | 0.017 | 0 |
| tokyo | senior | 1 | 660 | 556 | 0.009 | 0.019 | 0 |
| tokyo | senior | 2 | 770 | 732 | 0.022 | 0.024 | 0 |
| tokyo | senior | 3 | 814 | 754 | 0.023 | 0.025 | 0 |
| kyoto | youth | 1 | 10416 | 10416 | 0.520 | 0.534 | 0 |
| kyoto | youth | 2 | 10585 | 10585 | 0.526 | 0.513 | 0 |
| kyoto | youth | 3 | 10586 | 10586 | 0.529 | 0.526 | 0 |
| kyoto | adult | 1 | 1249 | 1249 | 0.061 | 0.058 | 0 |
| kyoto | adult | 2 | 1485 | 1485 | 0.062 | 0.061 | 0 |
| kyoto | adult | 3 | 1490 | 1490 | 0.062 | 0.061 | 0 |
| kyoto | senior | 1 | 534 | 493 | 0.018 | 0.019 | 0 |
| kyoto | senior | 2 | 755 | 639 | 0.021 | 0.022 | 0 |
| kyoto | senior | 3 | 808 | 660 | 0.021 | 0.022 | 0 |

## E3: Interest boost 0 versus 8

Six adult one-day cases compare matching-category stops and base value (value after souvenir valuation but before R6). Matching stops increased in three cases and were unchanged in three; they did not decrease. Base value changed only where the selected plan changed.

| City | Categories | Boost 0 matches/stops | Boost 8 matches/stops | Boost 0 base value | Boost 8 base value |
|---|---|---:|---:|---:|---:|
| kyoto | shrine, temple | 4/7 | 4/7 | 89.000 | 89.000 |
| tokyo | market, shopping_district | 2/6 | 3/5 | 76.000 | 68.000 |
| tokyo | museum, park, garden | 0/6 | 2/6 | 76.000 | 68.000 |
| kyoto | garden, temple_garden | 0/7 | 2/7 | 89.000 | 84.000 |
| osaka | food, market | 1/6 | 1/6 | 74.000 | 74.000 |
| hiroshima | museum, park | 0/6 | 1/6 | 65.000 | 65.000 |

## Limitations and remaining owner task

- Local travel uses straight-line distance and fixed speeds; it is not a transit itinerary.
- Days are planned sequentially; the multi-day total is not globally optimal.
- Place scores, hours, and coordinates remain unverified. Roadmap P5.3 requires owner/source verification; agent rules prohibit network calls and independently changing dataset contents or verification flags. Keep verified flags false until the owner confirms the data.
- Optional figures results/fig_e1.png and results/fig_e2.png were not generated because Matplotlib is unavailable in this environment; printed experiment tables are available through python3 -m travelplanner.experiments.
