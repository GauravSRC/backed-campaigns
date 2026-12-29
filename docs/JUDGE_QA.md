# Backed judge notes

## Which part learns?

The project fits two candidate LightGBM Tweedie regressions and a smeared Ridge regression on earlier next-post events. Tuning RMSE chooses the mean head. Three other LightGBM heads estimate individual conditional quantiles in log space. The server scores the chosen numeric model against anonymous histories. Risk-adjusted means buy actual discrete offers in an exact dynamic program. The recent-average comparison can be selected separately. Language only interprets fictional management requests.

## What is the measured result?

<!-- results:start -->

Training commit `c3601836045c2585f8dcd1c0f902cbeeb21f9536`. Day 7 cumulative organic views, conditional on an observed post.

| Cohort | Predictor | n | log MAE | RMSLE | raw MAE | Spearman |
|---|---|---:|---:|---:|---:|---:|
| Full | Trained | 4,412 | 1.954 | 2.240 | 149,454.0 | 0.854 |
| Full | Recent | 4,412 | 0.935 | 1.405 | 55,972.5 | 0.835 |
| Full | Ridge | 4,412 | 1.954 | 2.240 | 149,454.0 | 0.854 |
| Common | Trained | 31 | 2.027 | 2.301 | 159,699.0 | 0.874 |
| Common | Recent | 31 | 0.951 | 1.267 | 17,799.2 | 0.898 |
| Common | Gemini | 31 | 0.912 | 1.236 | 18,035.4 | 0.892 |

Gemini completed 31 of 32 attempts. Common rows are successful guesses only.
Individual coverage 83.7% against 80% nominal. Mean width 92,064.9 views and interval score 368,758.8.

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

<!-- results:end -->

## What could the planner know?

Each event has a shared UTC decision cutoff. Earlier outcomes become features only after publication plus eight days. Earlier post topics and sanitized archived text can have been edited. The target's creative, category, publication time and first-day engagement are unavailable. Future publication metadata recovered via the API labels and orders events. Hydration happens later, so status changes, survivorship and missing records matter. Filtering by archive-wide post count also restricts the cohort retrospectively.

## What happens if the specialists disagree?

A topic with growing share may move up the 60-creator shortlist. The mean supplies value but sparse or volatile history flags a review, subject to a combined spend cap. The risk preference discounts the gap to the individual lower reference. The displayed alternatives recompute the same decision with one extra constraint. A creator can improve the point total and still lose on this score. A review is a request for extra scrutiny, never a fraud label.

## How should a range be read?

The individual target is nominal 80% on observed next posts. Frozen calibration uses a finite-sample rank. Check empirical coverage and width by period and support. Time drift and dependence matter. Portfolio scenarios aggregate views across creators within each calibration-residual draw first. Shared and independent shocks show sensitivity. Repeated bookings scale linearly with perfectly shared shocks. No portfolio coverage level has been established.

## Is a larger archived account always better?

The benchmark uses the median archived subscriber **rank**, with unknown snapshot timing. Values are normalized and never displayed as counts. The lower-rank sensitivity uses the minimum. Prices, booking availability and campaigns are simulated. Replay compares the same ceilings and constraints with the first later observed post. It reports missing deliveries and yields in a sampled corpus. It cannot establish paid marketing lift.

## What can go wrong?

No chronological support blocks the experiment. Scarce calibration or missing Gemini comparisons block promotion. Small test slices, volatile histories, selection into observed delivery and edited archives can all weaken conclusions. A quota error leaves the current revision intact. Infeasible locks are displayed until explicitly changed. Fee and forecast assumptions are versioned. Approval is stored per browser, with no payment or messaging.

## Why no mandatory computer vision or hosted ML worker?

The booking decision precedes the creative. Future thumbnails would leak content. Optional frozen text features use earlier material only. Numeric trees and history vectors permit Node inference, deterministic replay and a small deployment. Production would need rights and retention review, consented paid-campaign and audience measurements, fresh monitoring, protected shared storage, a durable quota service, and prospective validation against a predeclared booking policy.
