# Measured release verification · 29 December 2026

The [production manifest](../artifacts/production/manifest.json) records model `23022b38721af3a8`. The original production handoff had 18 allowed files and all 17 recorded SHA-256 digests matched. The [adaptive recovery record](ADAPTIVE_CALENDAR_PROTOCOL.md) explains why the training library commit alone does not specify the experiment.

- The importer checked provenance, chronology, disclosure fields, metrics and replay. [Offline tests](../tests/test_measured_release.py) recompute absolute errors, log errors, Spearman correlations, realized coverage and budget totals. All 42 Python tests passed. TypeScript type checks, 14 unit tests and the production build passed.
- Five production parity cases passed. Maximum absolute difference was 1.40 × 10⁻⁹ views and maximum relative difference was 5.41 × 10⁻¹⁵ or less.
- A public signed-out Chromium session confirmed [real-mode health](https://backed-campaigns.vercel.app/api/health), model version, a live fictional sunscreen interpretation, both desktop and mobile planning, evidence and the version-specific approval export. The initial nine-second provider deadline was rejected. The corrected request uses a 15-second provider timeout. Local rules remain available during provider failure.
- Mobile dark mode and reduced motion were inspected at 375 × 812. The desktop recording uses the same version served locally from the production build. The report includes a signed-out public evidence screenshot. No external purchase or creator contact occurs.
- The [current submission flags](../submission/completion.json) and [release checklist](../release_status.json) distinguish a local media package from a verified public video link. The team-size wording conflicts on the [public listing](https://api.unstop.com/hackathons/encode-2027-code-to-innovate-udgam27-iit-guwahati-1858368). Confirm solo eligibility and check the signed-in upload limit before submitting.

## Earlier checks · 28 December 2026

This record describes software and source checks before date hydration. For the latest release state use [release_status.json](../release_status.json). For model results use the regenerated README section and the production manifest when present.

| Check | Outcome |
| --- | --- |
| Exact SMTPD CSV | 608,627,296 bytes. SHA-256 matched. Full count and target audit in [DATA.md](DATA.md). |
| Date hydration | Blocked at credential lookup. Zero YouTube requests. 30,004 posts in the first cohort remain unverified. |
| Python | 39 tests passed on CPython 3.11.13. Matplotlib produced pyparsing deprecation warnings. |
| TypeScript | Type check and 14 Vitest tests passed on Node 22.14.0. Includes brute-force comparison, specialist interventions and grounded approval exports. |
| Regression parity | Five development references. Largest absolute difference 5.22 × 10⁻⁸ views, relative difference 3.54 × 10⁻¹⁵ using a unit denominator floor. Both supervised head families tested. |
| Browser | Production Next build and four Playwright cases passed, covering 1440px and 375px, keyboard revision, saved approvals, error recovery and unsupported scope. |
| Deployment | [Vercel Hobby](https://backed-campaigns.vercel.app) served development model 33ee1f3dc426548f. Signed-out desktop and mobile flows verified through forced inclusion, budget cut, JSON download and evaluation. No server Gemini key. |
| Notebook | Actual config, checkout and installation cells ran outside the developer checkout against public revision 14f65504204d1e2922d979914e1812cf26bfab88 on Windows Python 3.12.3. Isolated install, synthetic training, replay and parity passed. No paid or authenticated research API was used. The prefilled notebook independently verifies the final development SHA and configuration. |
| Release | Development import was rejected by the model gate with no production directory created. The fixture route generated five watermarked pages, a 120-second captioned application walkthrough and a draft ZIP. |

The local development benchmark used the complete fixture bundle of 208,353 bytes. Model loading took 103.41 ms, catalog inference 6.19 ms, the first optimization and scenarios 44.86 ms and 50 warm repetitions averaged 7.90 ms. The Next server and static build directories totaled 3,344,822 bytes. These workstation measurements do not predict Vercel cold starts, production model size or Gemini latency.

The remote check is separate from the release gate for a real model. A transient mobile hydration timeout occurred on one repeated run. The probe retries a cold load once before interaction, preserving any already submitted request. GitHub Actions ran the locked Linux build and browser gates on [the integrated development revision](https://github.com/GauravSRC/backed-campaigns/actions/runs/52335940541).

Training and public evaluation require the owner's free allowances and the later calendar support gate. The experiment does not replace missing dates with row order, turn missing delivery into a publication claim, or substitute a saved guess for a real Gemini response.
