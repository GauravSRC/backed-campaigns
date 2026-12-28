# Development verification · 28 December 2026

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
