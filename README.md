# Backed

**Creator campaign decisions backed by evidence.** Built by Gaurav Singh for team outlier, EnCode 2027 · Spend It Right.

[Open the planner](https://backed-campaigns.vercel.app) · [Inspect the evidence](https://backed-campaigns.vercel.app/evidence) · [Check release readiness](release_status.json) · [Train and release](docs/MANUAL_ACTIONS.md)

## Try the decision loop

Start with “We are launching a sunscreen for college students with ₹10 lakh.” Build the plan and inspect a creator’s previous posts, typical outcome and individual interval. Use **Why not this creator?** to force an alternative into the plan and see the replacements and price sweep. Type “Cut the budget to ₹6 lakh.” Review the changes and approve that version. Download JSON with its evidence, or print the approved plan to PDF.

The site labels its catalog at the top of every page. **Demo data** means constructed software examples. **Historical data** requires a separately validated SMTPD run. Use fictional briefs only. Free-tier Gemini inputs may be used to improve Google services. Approval is local to the current browser and has no financial effect.

## Research status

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

## Run locally

Use Node 22.x with npm. No key is needed to try the local rules and development catalog.

```sh
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000). For language interpretation, set GEMINI_API_KEY and GEMINI_MODEL in an ignored .env.local file. The default model is gemini-3.1-flash-lite. The server never needs YOUTUBE_API_KEY. Set BACKED_DEMO_MODE to development or real to require a particular bundle, or leave it unset to prefer an installed production bundle.

## Architecture

| Component | Responsibility |
| --- | --- |
| [Data and temporal protocol](docs/DATA.md) | Verify the exact archive, quarantine conflicts, retrieve only public event metadata and build as-of histories. |
| [Training and inference](docs/MODEL.md) | Compare supervised mean heads, fit quantiles, freeze, calibrate, test and export anonymous numeric trees or coefficients. |
| [Decision engine](docs/ALLOCATION.md) | Apply topic priority, review caps and downside preference. Use one exact allocation engine for alternatives and historical replay. |
| [Application](docs/ARCHITECTURE.md) | Next.js scores the catalog on the server. Browser revisions recompute with the same predictions and common scenario draws. A server route validates bounded language intents. |
| [Release](docs/RELEASE.md) | Check file identities, metrics, chronology, parity and UI. Record the running application and generate the report, captions and submission ZIP. |

There is no database, hosted Python worker, creator outreach or live social crawl. The client uses anonymous aliases and original abstract SVG artwork. The Git history [guard](docs/COMMIT_PLAN.md) counts all ancestors and reserves one model and one final release commit.

## Verify

See the [development verification record](docs/VERIFICATION.md) for the measured local checks and their scope.

```sh
npm run verify
npm run parity -- artifacts/development
npm run build
npx playwright install chromium
npm run e2e
npm run bench -- artifacts/development
npm run smoke -- https://backed-campaigns.vercel.app
```

The locked Python 3.11 environment uses [uv](https://docs.astral.sh/uv/). On Windows the preflight prepares the project environment and browser. On Linux or macOS use .venv/bin/python for the test command.

```powershell
python scripts/launch.py --preflight
.venv\Scripts\python.exe -m pytest -q
python scripts/launch.py --fixture
```

The fixture release is always a draft. The generator writes into submission/ and keeps the large recording and ZIP out of Git. The editable report source is [scripts/release_report.py](scripts/release_report.py). It includes all pages and citations. The [demo timeline](scripts/release_video.py) follows a single plan through approval. Only the verified final release should be submitted.

## Reproduce the real experiment

Use [the standalone notebook](notebooks/01_backed_train_evaluate_export.ipynb) and the [account checklist](docs/MANUAL_ACTIONS.md). To regenerate the private Windows handoff on a clean published development revision, run the following command before model import.

```powershell
.venv\Scripts\python.exe scripts/handoff.py --site-url https://backed-campaigns.vercel.app
```

Review [judge notes](docs/JUDGE_QA.md) for the limits of the study. The [SMTPD paper](https://arxiv.org/abs/2503.04446) and [dataset](https://huggingface.co/datasets/zw773577332/SMTPD) describe the underlying observations. We estimate cumulative Day 7 organic views conditional on observing a next post. The data do not validate age, geography, delivery compliance, sponsorship effects, sales or incremental return. Subscriber information is an archived ranking with unknown snapshot time. The entire pricing schedule and campaign terms are simulated unless a quote is entered.
