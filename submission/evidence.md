Training commit `c3601836045c2585f8dcd1c0f902cbeeb21f9536`. Day 7 cumulative organic views, conditional on an observed post.

| Cohort | Predictor | n | log MAE | RMSLE | raw MAE | Spearman |
|---|---|---:|---:|---:|---:|---:|
| Full | Ridge | 4,412 | 1.954 | 2.240 | 149,454.0 | 0.854 |
| Full | Recent | 4,412 | 0.935 | 1.405 | 55,972.5 | 0.835 |
| Common | Ridge | 31 | 2.027 | 2.301 | 159,699.0 | 0.874 |
| Common | Recent | 31 | 0.951 | 1.267 | 17,799.2 | 0.898 |
| Common | Gemini | 31 | 0.912 | 1.236 | 18,035.4 | 0.892 |

Gemini completed 31 of 32 attempts. Common rows are successful guesses only.
Individual coverage 83.66% against 80% nominal. Mean width 92,064.9 views and interval score 368,758.8.

| Ceiling | Policy | Cutoffs | Total spend | Observed views | Delivery observed | W / T / L |
|---|---|---:|---:|---:|---:|---:|
| ₹10,00,000 | Downside | 2 | ₹8,00,000 | 414,937 | 83.3% | 2 / 0 / 0 |
| ₹10,00,000 | Most followed | 2 | ₹8,10,000 | 192,003 | 83.3% | 0 / 2 / 0 |
| ₹10,00,000 | Recent | 2 | ₹8,23,000 | 446,543 | 85.7% | 2 / 0 / 0 |
| ₹10,00,000 | Point | 2 | ₹8,00,000 | 414,937 | 83.3% | 2 / 0 / 0 |
| ₹6,00,000 | Downside | 2 | ₹5,65,000 | 89,156 | 75.0% | 1 / 0 / 1 |
| ₹6,00,000 | Most followed | 2 | ₹5,72,000 | 178,047 | 75.0% | 0 / 2 / 0 |
| ₹6,00,000 | Recent | 2 | ₹5,38,000 | 279,226 | 75.0% | 1 / 0 / 1 |
| ₹6,00,000 | Point | 2 | ₹5,65,000 | 89,156 | 75.0% | 1 / 0 / 1 |

The replay compares observed yield with the archived subscriber ranking at the same ceiling. Subscriber snapshot timing is unknown. Fees are simulated. Missing delivery contributes no observed views. This sampled archive cannot establish actual delivery or sponsorship effects.

Ridge had higher raw and log MAE than the recent average. Its slightly higher rank correlation has no established statistical significance. The average policy led at both budgets. Two dates cannot support reliable replay uncertainty. Removing trend left totals unchanged.

The original continuous calendar failed. Later publication support selected six dates retrospectively. Reproduction and selection limits are in https://github.com/GauravSRC/backed-campaigns/blob/main/docs/ADAPTIVE_CALENDAR_PROTOCOL.md.

Config SHA-256 `530a480a902153211045c8fa8cf08db651869d2521b918a4f7e0f09753ba4b4b`. See artifacts/production/manifest.json for source checksums, event support, model settings and limitations.
