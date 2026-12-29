# How the Day 7 model is trained

The decision is made before a creator's next post is known. The target is the first observed post's cumulative Day 7 views, conditional on observing that post in the supported search window. The window and counts come from `data_readiness.json`. [The data notes](DATA.md) explain how the publication calendar, aliases and mature histories are built. The production run requires real SMTPD trajectories and later public-status hydration.

## Reproduce the measured model

Start with [the executed adaptive protocol](ADAPTIVE_CALENDAR_PROTOCOL.md) and its [supplement](../notebooks/02_adaptive_calendar_recovery.ipynb). The procedure below describes the original design and optional experiments. Its single continuous calendar check blocked on the measured cohort.

## Original design

1. Use the [standalone Kaggle notebook](../notebooks/01_backed_train_evaluate_export.ipynb) with the exact development commit in the generated runbook. Enable Internet, check remaining free allowances and attach both secrets. Keep the notebook and all checkpoints private.
2. Choose CPU metadata mode by default. The optional `text_fusion` path also installs the frozen encoder dependencies. Only sanitized **prior** titles enter the encoder. Batched vectors stay in the private cache. A PCA projection of up to 12 components fits on observed training rows alone. Public snapshots contain component scores and no raw titles or encoder vocabulary. The ablation fits an additional metadata model on identical rows. No contemporaneous thumbnail or creative-preview model is used.
3. The checkout must match the pinned SHA and configuration digest. Its isolated Python environment loads the lockfile and editable project. Node 22 runs the same TypeScript optimizer and parity checks as the app. The bootstrap test runs outside the developer checkout with synthetic posts and no real API calls.

```powershell
python tests/test_training.py --bootstrap https://github.com/GauravSRC/backed-campaigns.git $(git rev-parse HEAD)
```

4. The only handoff is `backed_artifacts.zip`. Read `stages.json` in private output if a run stops. To resume, mount one prior private output and keep the SHA, mode, seed, model and baseline sample unchanged. If the CSV endpoint fails, mount a private copy of the exact file. Quota failures stop calls and can require waiting for quota reset.

## Selection and uncertainty

| Step | Rule fixed before test |
| --- | --- |
| Recent average | Arithmetic mean of up to five mature Day 7 outcomes. With no mature posts, use the category prior frozen at the first training decision. No-history events are reported separately and kept out of the booking pool. |
| Ridge | Impute training medians, standardize on train and regress log1p counts with alpha 10. Fold scaling into coefficients. Add log of the arithmetic mean of exponentiated training residuals to the intercept for Duan smearing. Clamp impossible negative counts to zero. A global smearing factor can miss heterogeneous variance. |
| Boosted mean | CPU LightGBM Tweedie, power 1.5, exponential link. Try 7 and 15 leaves with 65 rounds. No sigmoid or second exponentiation of the fitted mean. |
| Promotion | Choose the lowest tuning RMSE among these three supervised mean heads. Report the recent-average comparison separately even when it is stronger. Fit once on train. Lock selection when the tuning labels have matured. |
| Typical post | Independent 0.10, 0.50 and 0.90 LightGBM quantiles on log1p outcomes, 7 leaves and 65 rounds. Sort the three raw scores before inversion to avoid crossing. The middle score supplies the median. |
| Calibration | On later calibration decisions compute the maximum of zero, lower score minus actual log1p views, and actual log1p views minus upper score. Use ordered score number ceil(0.8 × (n + 1)), counting from one. Block finite intervals when this exceeds n. Subtract and add this correction before expm1 inversion. |
| Test | Every earlier label, including calibration, must be mature before its next phase. No refit or test-set recalibration. Aliases may recur, target videos may not. |

This implements a conservative version of [conformalized quantile regression](https://arxiv.org/abs/1905.03222). The individual nominal level is 80%. Measure the fraction covered on later observations, average raw width and interval score. The score is width plus ten times the amount outside the interval, in views. A 95% Wilson interval is descriptive and assumes independent observations. Social time drift and repeated creators can violate this assumption and [exchangeability](https://arxiv.org/abs/2202.13415). Inspect slices by date, history, seen or unseen alias, topic and forecast scale. Absent groups have no estimate.

MAE uses raw views. Log-MAE and RMSLE use log1p. Spearman is omitted for a constant or singleton group. The MAE ratio is model divided by recent average when the denominator is positive. For model minus average MAE, 400 paired resamples draw whole creator blocks or whole decision dates with replacement. Each estimate gives two percentile endpoints when at least two blocks exist. Each scheme assumes exchangeability across its own blocks and ignores dependence on the other axis. Few blocks yield fragile estimates.

## The Gemini comparison

The fixed sample is the first eligible observed test IDs ordered by a seeded hash of the alias-and-cutoff event ID. Neither outcomes nor errors enter this order. Set sample size and RPM using the account's actual free limits before running. The default requests up to 32 events with at most two calls per event. No automatic provider switch, paid model or search grounding is configured.

The [Gemini structured output request](https://ai.google.dev/gemini-api/docs/structured-output) receives only numerical history features, prior topic, mature views, recent average or prior, and search window. It never sees the trained forecast, published future post or test label. Success requires a finite nonnegative numeric response in the expected schema. Save the packet, settings, model, parsed response, per-attempt status, timing and response digest. Discard arbitrary malformed provider text for privacy. Results are cached by packet digest. A missing key, no successes or unattempted rows prevent release. Remaining failed attempts are explicit. The common comparison scores all methods on exactly the successful rows. Numerical methods also retain their full temporal test. A small or selective common set limits inference.

## Spending and deployment

The replay and planner share TypeScript decision code. The catalog takes at most 30 aliases per historical topic at the first eligible test decision in alias order, before inspecting delivery. Replay supplies the whole eligible pool at every complete cutoff. Both require a mature history and an archived subscriber rank. Ranking uses a deterministic aggregation whose snapshot timing is unknown. It does not enter the prediction model. Never infer that a missing next post in a sampled archive proves failed delivery.

The scenario reservoir samples up to 512 earlier calibration log1p residuals without replacement. Each record retains only anonymous topic and cutoff. Compare independent creator draws with a shared draw, keeping draws common across plans and fully shared for repeats of the same creator. The application sums simulated raw counts before taking portfolio quantiles. This sensitivity calculation does not establish joint dependence or campaign coverage.

Each exported tree contains numeric less-than-or-equal splits, missing directions and leaves. The first tree includes the initial score. LightGBM's no-missing-bin nodes interpret a missing input as numeric zero. Reject unsupported categorical or averaged trees. Cross-runtime checks use Python predictions at ordinary, missing, exact-threshold, extreme and interval inputs with absolute tolerance 0.00001 views plus relative tolerance 0.0000001. Both point-model families have software tests.

Developer testing uses `python -m backed_ml.fixture --out private/fixture`. This path generates synthetic events, skips Gemini, exercises replay and parity, and labels the entire output as development. No fixture is a production measurement. A production archive additionally requires the SMTPD digest, chronological audit, real baseline records and compatible code provenance.
