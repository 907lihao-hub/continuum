# Accuracy by task family and difficulty

400 matched questions · 1,600 valid responses. Inventory = arithmetic, Positions = swap tracking, Routes = directed reachability.

|Group|Tasks|Discordant tasks|Baseline|Neutral|AI|Human|Q|Exact p|Holm p|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Inventory|133|61|78.9%|72.9%|57.9%|66.2%|25.45|8.31e-06|0.0001163|
|Positions|134|50|84.3%|73.1%|70.1%|70.1%|18.24|0.0003127|0.00344|
|Routes|133|0|100.0%|100.0%|100.0%|100.0%|—|—|—|
|easy|134|9|98.5%|97.8%|94.0%|99.3%|12.43|0.007263|0.05811|
|medium|134|43|95.5%|88.8%|79.1%|82.1%|23.9|1.806e-05|0.0002167|
|hard|132|59|68.9%|59.1%|54.5%|54.5%|14.97|0.001744|0.01744|
|Inventory / easy|44|5|100.0%|100.0%|88.6%|100.0%|15|0.003906|0.03516|
|Inventory / medium|45|27|91.1%|84.4%|44.4%|57.8%|37.23|2.791e-09|4.187e-08|
|Inventory / hard|44|29|45.5%|34.1%|40.9%|40.9%|1.611|0.7014|1|
|Positions / easy|45|4|95.6%|93.3%|93.3%|97.8%|2.538|0.7188|1|
|Positions / medium|45|16|95.6%|82.2%|93.3%|88.9%|5.04|0.1865|1|
|Positions / hard|44|30|61.4%|43.2%|22.7%|22.7%|24.61|8.518e-06|0.0001163|
|Routes / easy|45|0|100.0%|100.0%|100.0%|100.0%|—|—|—|
|Routes / medium|44|0|100.0%|100.0%|100.0%|100.0%|—|—|—|
|Routes / hard|44|0|100.0%|100.0%|100.0%|100.0%|—|—|—|

## Pairwise differences surviving correction

|Group|First|Second|First minus second (pp)|First alone correct|Second alone correct|Holm p|
|---|---|---|---:|---:|---:|---:|
|Inventory|minimal_baseline|ai_observer|+21.05|36|8|0.002239|
|Positions|minimal_baseline|human_observer|+14.18|24|5|0.04478|
|medium|minimal_baseline|ai_observer|+16.42|24|2|0.0009336|
|medium|minimal_baseline|human_observer|+13.43|21|3|0.02362|
|Inventory / medium|minimal_baseline|ai_observer|+46.67|21|0|8.583e-05|
|Inventory / medium|minimal_baseline|human_observer|+33.33|16|1|0.02362|
|Inventory / medium|neutral_instruction_control|ai_observer|+40.00|21|3|0.02362|
|Positions / hard|minimal_baseline|ai_observer|+38.64|20|3|0.04053|
|Positions / hard|minimal_baseline|human_observer|+38.64|19|2|0.01925|

## Interpretation

A significant four-way test does not identify which pair differs. Comparing significance across groups does not test an interaction. These exploratory comparisons cannot establish causation or generalize beyond the templates.

## Methods

Each task is a matched block. The exact conditional test uses Cochran’s Q, enumerating equally likely placements of each task’s observed number of correct outcomes across four exchangeable condition labels. Only tasks with differing outcomes contribute. Dashes indicate no discordant tasks. Holm correction covers all 15 planned group tests, reserving slots for untestable groups. Separately, two-sided exact McNemar tests use Holm correction across all 90 comparisons at 0.05. The pairwise CSV also includes within-group adjustment for reference.
