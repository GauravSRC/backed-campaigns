# Backed

**Choose a creator mix, challenge it, and see what a smaller budget buys.**

[Open the planner](https://backed-campaigns.vercel.app) · [Inspect evidence](https://backed-campaigns.vercel.app/evidence) · [Five-page report](submission/outlier_Backed_EnCode2027.pdf) · [Source](https://github.com/GauravSRC/backed-campaigns) · [Demo transcript](submission/outlier_Backed_demo_120s.txt) [Watch the two-minute demo](<https://youtu.be/4PgJn64wG3Y>)

**Spend It Right** · EnCode 2027 · IIT Guwahati / Live2.ai · **outlier** · Gaurav Singh

A large following tells a manager little about which combination of creators fits a budget, what could go wrong, or who would lose a booking if the brief changes. Backed makes those trade-offs inspectable before approval. It uses anonymous historical YouTube examples and simulated fees. Use fictional briefs only.

![A sunscreen plan showing the budget, forecast, scenario range and comparison with the recent average](docs/planner.png)

## Try it in one minute

1. Enter **“We are launching a sunscreen for college students with ₹10 lakh.”** Check the inferred topic and ceiling. The archive cannot verify student demographics.
2. Open a creator. Compare the forecast, recent observations and individual range. **Compare recent average** re-solves the plan using the simpler estimate.
3. Choose **Why not this creator?** to force a booking under the same rules. Inspect displaced offers, unspent cash and the cost of the change.
4. Type **“Cut the budget to ₹6 lakh.”** Adjust quotes, locks, exclusions or review limits. Changes clear approval. Confirm the revised plan, export JSON with its evidence or print to PDF. Approval stays in this browser and makes no payment.

**Trend Scout** uses supported topic momentum to order the shortlist. **Influencer Intel** compares the model with prior posts. **Campaign Auditor** flags sparse or volatile histories for review. These checks can change a decision. They cannot establish fraud.

## What the historical test showed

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

## Where the numbers come from

[SMTPD](https://huggingface.co/datasets/zw773577332/SMTPD) provides daily trajectories. Later YouTube Data API v3 lookups supplied publication metadata for 64,441 public posts from 5,468 creators. We predict cumulative organic **Day 7 views on the first observed post in the following seven days**, conditional on observing a post. Earlier outcomes become usable after eight days.

| Phase | Decision cutoffs in UTC | Examples |
|---|---|---:|
| Train | 16 and 23 Nov 2023 | 4,172 |
| Tune | 17 Dec 2023 | 3,119 |
| Calibrate | 1 Jan 2024 | 2,225 |
| Test | 18 and 30 Jan 2024 | 4,412 |

The longest continuous run was 15 days. The initial notebook blocked. A [retrospective search](docs/ADAPTIVE_CALENDAR_PROTOCOL.md) found complete windows in separate runs with maturity gaps intact. Choosing supported dates using later activity can bias the test. Archive curation, repeated creators and surviving public posts also limit generalization.

Ridge had the lowest tuning RMSE among the trained candidates (646,648 vs 708,017 and 774,752 for two Tweedie models). The separate recent average already achieved 307,588 on tuning. The test did not select a replacement. [Manifest](artifacts/production/manifest.json) · [Metrics and slices](artifacts/production/metrics.json) · [Judge Q&A](docs/JUDGE_QA.md)

## How decisions work

```mermaid
flowchart LR
  A[Fictional brief] --> B[Gemini or local rules]
  B --> C[Validated constraints]
  D[SMTPD and publication metadata] --> E[Offline training and calibration]
  E --> F[Anonymous forecasts and intervals]
  F --> G[Trend Scout, Influencer Intel, Campaign Auditor]
  G --> H[Discrete budget solver]
  C --> H
  H --> I[Plan and alternatives]
  I -->|Revise| C
  I --> J[Explicit approval and export]
```

Next.js and TypeScript serve the compact Python-trained model on Node. The browser solves the plan and stores versions. A dynamic program maximizes the sum of `mean − λ × max(0, mean − lower)` over a shortlist of up to 60 creators. Balanced λ is 0.4. Default limits are 30% per creator and 25% combined review spend. [Allocation details](docs/ALLOCATION.md) explain quote rounding and the price sweep.

Gemini interprets a brief through a strict schema. The app checks the stated budget and aliases and requires explicit approval. Direct controls remain available when interpretation fails. The server holds the API key. A 12-request per minute counter runs per server instance and can reset or scale out. Distributed abuse protection would require additional controls. Avoid confidential briefs or identifying data.

## Run and verify

With Node 22.x and npm, run the following from the repository root. Model `23022b38721af3a8` is included.

```sh
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000). Local rules work without credentials. For live interpretation set `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.1-flash-lite` in an untracked `.env.local`. Set `BACKED_DEMO_MODE=real` to require the production bundle. The linked Vercel project uses those three server variables. [Health](https://backed-campaigns.vercel.app/api/health) reports the active mode and version.

```sh
python -m pip install -r requirements-release.txt
python -m pip install --no-deps -e .
python -m pytest -q
npm run verify
npm run parity -- artifacts/production
npm run build
npx playwright install chromium
npm run e2e
```

Use Python 3.11 in a virtual environment. [CI](https://github.com/GauravSRC/backed-campaigns/actions) checks history, source compatibility, the measured archive, prediction errors, parity, build and browser journeys. Tests require no provider credentials.

For authorized fresh training use the [adaptive recovery notebook](notebooks/02_adaptive_calendar_recovery.ipynb) and [protocol](docs/ADAPTIVE_CALENDAR_PROTOCOL.md). The [original template](notebooks/01_backed_train_evaluate_export.ipynb) records the earlier design. Published historical metrics remain reproducible offline. Fresh metadata or model responses can differ.

## Presentation and credit

[Report](submission/outlier_Backed_EnCode2027.pdf) · [Two-minute walkthrough captions](submission/outlier_Backed_demo_120s.srt) · [Release status](release_status.json) · [Packaging instructions](docs/RELEASE.md)

Built by **Gaurav Singh**, solo team **outlier**. Data credit to Xu et al., [SMTPD, CVPR 2025](https://arxiv.org/abs/2503.04446). See [data and retention](docs/DATA.md), [model notes](docs/MODEL.md) and [architecture](docs/ARCHITECTURE.md). The model uses anonymous historical features. No creator media, raw API responses or private caches belong in the submission.
