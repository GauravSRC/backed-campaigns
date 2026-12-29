# How the historical calendar was chosen

The [original notebook](https://github.com/GauravSRC/backed-campaigns/blob/main/notebooks/01_backed_train_evaluate_export.ipynb) could not produce this experiment on its own. It tried the 30,000-post prefix, the 60,000-post prefix and all 85,274 eligible archived posts. After 1,708 YouTube requests, 64,441 public observations from 5,468 creators remained. There were 16 uninterrupted runs of sampled UTC dates from 17 May 2023 to 7 February 2024. The longest lasted 15 days. Even the shortest original schedule needed nine days of history, four one-day search windows and three eight-day maturity gaps. Preparation stopped before fitting.

We designed the recovery **after this failure**. It was exploratory. The [supplement](https://github.com/GauravSRC/backed-campaigns/blob/main/notebooks/02_adaptive_calendar_recovery.ipynb) preserves the working setup and the executed recovery cell. Its added preparation step recreates the cache prerequisite. The training SHA identifies the library called by the notebook. The notebook supplies additional scheduling logic outside that library.

## Six decisions

All cutoffs are at 23:59:59.999999 UTC. Each target is the first observed organic post in the next seven days, conditional on observing one. Search windows are inclusive by date below. Day 7 refers to cumulative daily views in SMTPD, with one additional day before a label becomes available.

| Partition | Cutoffs | Search dates | Observed events | With mature history | Last label available |
|---|---|---|---:|---:|---|
| Train | 16 and 23 Nov 2023 | 17–23 and 24–30 Nov | 4,172 | 3,449 | 8 Dec 2023 |
| Tune | 17 Dec 2023 | 18–24 Dec | 3,119 | 3,119 | 1 Jan 2024 |
| Calibration | 1 Jan 2024 | 2–8 Jan | 2,225 | 2,200 | 16 Jan 2024 |
| Test | 18 and 30 Jan 2024 | 19–25 Jan and 31 Jan–6 Feb | 4,412 | 4,396 | 14 Feb 2024 |

1. The cached preparation records were complete. The recovery enforced zero additional publication requests. It grouped timestamps by UTC day and counted distinct creators with at least one prior post eight days old and a subsequent post inside each candidate window.
2. The search tried widths 14, 7, 3 and 1 days in that order within individual runs first. It then pooled whole candidate windows across runs in the same width order. Each eligible day of a selected window had at least one public observation globally. The seven-day width was the first supported choice. Gaps can fall **between** windows. No window bridges a missing date.
3. For each partition, a dynamic program maximized summed mature support among nonoverlapping cutoffs, using later date tuples to break ties. Caps were 18, 5, 5 and 5 cutoffs. Minimum mature event counts were 40, 8, 12 and 10. The pooled search began one day after the earliest observed post matured. The forward pass established earliest feasible ends. The reverse pass chose the last feasible solution at each boundary. Eight days separate a preceding search window's end from the next partition's first decision.
4. Features used prior observed posts and their then-mature outcomes. Topic priors froze at the first training decision. The supervised model was chosen by tuning RMSE and frozen before calibration. The audit reports 13,928 unique observed targets, zero late features, and no reuse of target posts. The test period did not choose the model. The later Gemini sample selection was deterministic within that period.

## Limits on interpretation

Publication density **after** the cutoffs determined which windows qualified. This selects active periods retrospectively even though the search did not use view errors. Status was also checked later. Edited histories, survival, repeated creators, archive curation and a minimum number of posts can all affect the cohort. Global coverage cannot establish whether an individual creator delivered. Missing posts contribute zero observed replay yield. The two test decisions cannot support reliable bootstrap uncertainty or general claims about sponsorships. Simulated prices and archived subscriber ranks of unknown vintage are decision assumptions.

## Reproduction

- To check the released numbers without a key, use the [manifest](https://github.com/GauravSRC/backed-campaigns/blob/main/artifacts/production/manifest.json), [calendar and audit](https://github.com/GauravSRC/backed-campaigns/blob/main/artifacts/production/data_readiness.json), [predictions](https://github.com/GauravSRC/backed-campaigns/blob/main/artifacts/production/evaluation/predictions.parquet) and [replay](https://github.com/GauravSRC/backed-campaigns/blob/main/artifacts/production/evaluation/replay_results.json). Run `python -m pytest -q` with the release dependencies and `npm run parity -- artifacts/production`. Tests recompute the metrics and inspect every window.
- For a new authorized experiment, keep the [Kaggle supplement](https://github.com/GauravSRC/backed-campaigns/blob/main/notebooks/02_adaptive_calendar_recovery.ipynb) private. Use CPU, Internet, the two Kaggle secrets named in the first cell and the original [SMTPD dataset](https://huggingface.co/datasets/zw773577332/SMTPD). Review [permissions and retention](https://github.com/GauravSRC/backed-campaigns/blob/main/docs/DATA.md) and quota first. It checks the CSV digest and the repository at `c3601836045c2585f8dcd1c0f902cbeeb21f9536`. Run the setup and preparation. A current authorized checkpoint can be mounted under the input directory. Proceed to recovery only on the documented calendar blocker.
- The result is `calendar_retry/backed_artifacts.zip`. Preserve the first readiness report separately. The root stage file can still reflect the original failure. Never publish raw CSVs, identifiers, keys, caches, provider responses or executed notebooks. A new lookup may change the cohort, and Gemini output and availability may change. Exact replay of the dated metadata requires authorized access to that snapshot.
- The SHA-256 of the final cell source as executed, encoded in UTF-8 without reformatting, is `943105c26977fa767a59355238ace968e954599779315e2062ca01c66f27cf1a`. Its script calls the pinned event builder, split checks and training/export pipeline after recalculating calendar support. The original training and configuration digests remain in the manifest.
