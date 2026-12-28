# Backed

**Creator campaign decisions backed by evidence.** Built by Gaurav Singh for team outlier, EnCode 2027 · Spend It Right.

[Open the planner](https://backed-campaigns.vercel.app) · [Inspect the evidence](https://backed-campaigns.vercel.app/evidence) · [Check release readiness](release_status.json) · [Train and release](docs/MANUAL_ACTIONS.md)

## Try the decision loop

Start with “We are launching a sunscreen for college students with ₹10 lakh.” Build the plan and inspect a creator’s previous posts, typical outcome and individual interval. Use **Why not this creator?** to force an alternative into the plan and see the replacements and price sweep. Type “Cut the budget to ₹6 lakh.” Review the changes and approve that version. Download JSON with its evidence, or print the approved plan to PDF.

The site labels its catalog at the top of every page. **Demo data** means constructed software examples. **Historical data** requires a separately validated SMTPD run. Use fictional briefs only. Free-tier Gemini inputs may be used to improve Google services. Approval is local to the current browser and has no financial effect.

## Research status

<!-- results:start -->
The real CSV passed the checksum and trajectory audit. The archive has 282,481 rows and 197 conflicting video IDs. Quarantining every conflicting version leaves 281,964 posts. A single invalid creator-group placeholder accounts for 11,292 posts. Excluding that group leaves 6,959 repeated creators with 85,274 posts. The deterministic first cohort contains 30,004 posts.

Publication and public-status hydration is pending. No real temporal test, recent-average comparison, Gemini comparison, interval coverage measurement or spending replay has been completed. Development predictions and the watermarked walkthrough cannot serve as competition evidence.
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
