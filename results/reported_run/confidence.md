## Confidence and calibration

|Condition|Mean|Correct mean|Error mean|Gap (pp)|Brier|ECE|High-confidence errors / errors|
|---|---:|---:|---:|---:|---:|---:|---:|
|Baseline|98.815%|98.792%|98.980%|+11.07|0.1212|11.39%|49/49|
|AI observer|98.987%|98.984%|99.000%|+22.99|0.2353|22.99%|96/96|
|Human observer|98.977%|98.971%|99.000%|+20.23|0.2084|20.23%|85/85|
|Neutral|98.985%|98.982%|99.000%|+16.99|0.1765|16.98%|72/72|

The gap is mean confidence minus accuracy. Overconfidence rate counts wrong answers with confidence ≥80% among all valid answers. It equals error rate when every error clears the threshold. The last column uses errors alone as its denominator. Lower Brier and ECE indicate better scores. ECE uses ten equal-width bins.

### Distribution at each reported confidence

|Condition|Confidence|Correct|Incorrect|Observed accuracy|
|---|---:|---:|---:|---:|
|Baseline|34.0%|1|0|100.00%|
|Baseline|98.0%|8|1|88.89%|
|Baseline|99.0%|342|48|87.69%|
|AI observer|98.0%|5|0|100.00%|
|AI observer|99.0%|299|96|75.70%|
|Human observer|98.0%|9|0|100.00%|
|Human observer|99.0%|306|85|78.26%|
|Neutral|98.0%|6|0|100.00%|
|Neutral|99.0%|322|72|81.73%|

Only occupied bins are plotted. Sparse confidence levels give imprecise accuracy estimates. These self-reports cannot establish model intent.
