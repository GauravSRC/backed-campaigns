# Backed judge notes

## Which part learns?

The project fits two candidate LightGBM Tweedie regressions and a smeared Ridge regression on earlier next-post events. Tuning RMSE chooses the mean head. Three other LightGBM heads estimate individual conditional quantiles in log space. The server scores the chosen numeric model against anonymous histories. Risk-adjusted means buy actual discrete offers in an exact dynamic program. The recent-average comparison can be selected separately. Language only interprets fictional management requests.

## What is the measured result?

<!-- results:start -->

**Recent averages made smaller errors than Ridge.** Across 4,412 later posts, the trained model missed by 149,454 views on average. The recent average missed by 55,972. Ridge ranked the outcomes somewhat better, with no established statistical significance.

| Test population | Estimate | Posts | MAE in views | Log MAE | RMSLE | Spearman |
|---|---|---:|---:|---:|---:|---:|
| Full | Ridge | 4,412 | 149,454.0 | 1.954 | 2.240 | 0.854 |
| Full | Recent average | 4,412 | 55,972.5 | 0.935 | 1.405 | 0.835 |
| Common | Ridge | 31 | 159,699.0 | 2.027 | 2.301 | 0.874 |
| Common | Recent average | 31 | 17,799.2 | 0.951 | 1.267 | 0.898 |
| Common | Gemini | 31 | 18,035.4 | 0.912 | 1.236 | 0.892 |

Gemini 3.1 Flash Lite returned 31 usable guesses for 32 sampled posts. One transport failure and the small sample limit interpretation. The recent estimate uses up to five mature posts and falls back to a frozen prior without history.

**Calibration.** The nominal 80% individual ranges contained 3,691 of 4,412 outcomes (83.66%). Their mean width was 92,065 views. Separate LightGBM quantiles and Ridge means can disagree. Ridge exceeded the upper estimate on 3,105 rows. Portfolio ranges simulate correlated and independent shocks. They have no calibrated campaign coverage.

**Replay.** Each cell below totals observed views over two historical decisions with the same ceiling per decision. An absent post adds zero to observed yield. Missing observations cannot prove non-delivery.

| Ceiling | Downside-aware | Most followed | Recent average |
|---|---:|---:|---:|
| ₹10 lakh | 414,937 | 192,003 | **446,543** |
| ₹6 lakh | 89,156 | 178,047 | **279,226** |

Recent averages led both comparisons. The downside policy beat follower rank at ₹10 lakh and trailed at ₹6 lakh. Removing trend left observed totals unchanged. Two dates cannot support reliable bootstrap inference. Fees and availability are simulated, subscriber-rank snapshot timing is unknown, and sponsorship lift remains unmeasured.

<!-- results:end -->

## Why keep Ridge if the average was better?

The question was which supervised candidate minimized tuning RMSE. Ridge scored 646,648 views. Tweedie with 7 and 15 leaves scored 708,017 and 774,752. The separately measured recent average did better even on tuning (307,588). Replacing the frozen winner after reviewing the test would confuse exploratory findings with validation. The manager can compare plans under either assumption. A new study should include the average in selection before scoring a fresh period.

The gap has practical consequences. Mean forecasts averaged 174,822 views while observations averaged 68,689. Ridge estimates a mean after a log transform and smearing correction. LightGBM estimates separate quantiles. They need not agree. Across creators with 3–4 mature posts, Ridge MAE reached 161,452 vs 46,513 for the recent average. Inspect the actual history before relying on a forecast.

## How did the original preparation fail?

The longest continuous run lasted 15 days. The [adaptive recovery](ADAPTIVE_CALENDAR_PROTOCOL.md) used publication support to select six complete seven-day windows across separate runs, with eight-day maturity gaps. It used later activity to select those windows, so this was an exploratory historical evaluation. Observed example counts were 4,172 for training, 3,119 for tuning, 2,225 for calibration and 4,412 for testing. A later publication in the sample defines an opportunity to score a forecast. The archive cannot establish a creator's complete posting history.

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
