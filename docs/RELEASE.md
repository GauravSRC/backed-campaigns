# Release and recovery

The published artifact uses the [adaptive calendar protocol](ADAPTIVE_CALENDAR_PROTOCOL.md). For an authorized reproduction, use the [clean recovery notebook](../notebooks/02_adaptive_calendar_recovery.ipynb). The original template blocked before training. The first model release is already on main. Do not repeat the import on an installed release.

Run from the repository root on Node 22 with Python 3.11 and uv available. The launcher locates the project virtual environment, installs the pinned release requirements, checks npm’s installed lock against the project lock, uses `npm ci` when needed and installs Chromium. It runs the finalizer with the environment's own Python. A prepared environment can also run `python scripts/finalize.py` directly.

## Prove the toolchain

```powershell
python scripts/launch.py --preflight
python scripts/launch.py --fixture
python scripts/launch.py --fixture --site-url https://backed-campaigns.vercel.app
```

Preflight launches the headless browser, checks ffmpeg and ffprobe, imports the PDF renderer and verifies the INR glyph in both font weights. It looks in `.tools` and the system path for media tools, then uses the pinned static-ffmpeg package. Windows Arial, macOS Arial and Linux DejaVu Sans are supported. A machine without these fonts can place licensed TTF weights at `.tools/Regular.ttf` and `.tools/Bold.ttf`.

The fixture invocation is for a development checkout before any model import. It exercises the release workflow against the development catalog and also validates `private/fixture/backed_artifacts.zip` when present. It cannot commit, publish links or install a production catalog. The five-page draft and two-minute captioned walkthrough are software checks. Numeric fixture outputs are never counted as competition measurements.

## Publish one model commit

Download only the public bundle from Kaggle. Keep its raw checkpoint output private. Follow the exact local paths in `RUNBOOK.generated.md`. These examples assume the browser saved the bundle to Downloads.

```powershell
python scripts/launch.py --phase model --artifact "$HOME\Downloads\backed_artifacts.zip" --commit --push
```

A bare `--artifact FILE` invocation installs locally and prepares a draft without committing. The model phase performs these checks before changing the deployed catalog.

1. Expand only known filenames under a temporary directory on the same volume. Reject duplicates, traversal, links, executables, excessive expansion and malformed data.
2. Verify checksums, origin, source counts, calibration maturity, code ancestry, training/config hashes and anonymous output. Recalculate test errors, interval coverage and width, cross-check common Gemini rows and reconcile replay spending and outcomes. The exporter runs the same checks. Checksums detect drift and corruption. Only use artifacts from your own trusted notebook run.
3. Run the TypeScript parity checks on staged numeric trees or linear coefficients. Move the existing model aside, activate the candidate by directory rename and restore the prior directory on a failed build or browser check. Avoid concurrent finalizers or local servers during this swap.
4. Run type checks, unit tests, a production build, browser checks and the benchmark. Cache measurements for this exact application and bundle under `private/release`. Refresh README and judge notes from the measured metrics. The application loads its evidence, cards, scenarios and catalog directly from the validated bundle.
5. A guarded commit stages the production catalog and measured documents only. Before pushing, the branch and push destination must match this project. The guard counts the full commit graph and retains a slot for the final links. If a push fails after commit, run `git push origin HEAD:refs/heads/main`. A repeat invocation with the same installed bundle cannot create another model commit.

For later UI-only changes, the original training SHA must be an ancestor with the same training sources, configuration and dependency hashes. Changing the training logic or replay algorithm invalidates the import. The readiness audit does not establish external advertising rights or identify causal effects.

## Verify deployment and record the application

Once the measured model commit is on GitHub and Vercel has served it, substitute the public site URL. The browser checks the remote application and its model version. For stable timing, recording uses the same verified Next.js build from the local production server. Set the same key and model locally for live interpretation. The film uses local rules if the provider is unavailable. Only a successful public Gemini check enables final release. The optional fixture site flag checks the public development app and adds its URL to a watermarked draft.

```powershell
python scripts/launch.py --phase assets --site-url "$env:BACKED_SITE"
```

The assets phase checks public accessibility and runs desktop and mobile browser verification against that deployment. The active model must match the local production bundle. The server needs its Gemini key for live interpretation verification. Quota and connectivity failures keep the release pending. The browser recording uses actual plan calculations and the anonymous catalog. The caption strip and subtitle timing follow the manager from the brief through approval. No speech or music is required.

The MP4 is `submission/outlier_Backed_demo_120s.mp4`. Review the footage, ready-to-read script, SRT, and the rendered PDF pages in `private/release/production`. Review the narrative, privacy and applicable rights before uploading. If a recording is missing or its application, model, site or caption inputs changed, the assets phase records again. Use `--record-demo` for an explicit retake. Upload the MP4 with public, signed-out viewing enabled. This step creates no commit.

## Publish the final report and links

```powershell
python scripts/launch.py --phase links --site-url "$env:BACKED_SITE" --video-url "$env:BACKED_VIDEO" --commit --push
```

Use a permanent HTTPS video link. Automated checks request the page without credentials, follow only public URLs, and look for a video stream or embedded player. Confirm access from a signed-out browser as hosts can impose regional, age or playback restrictions after an HTTP success. The links phase reuses the recorded asset and measured timings. It stops if that capture is stale. An updated URL does not trigger training, prediction changes or another recording.

The release contains `README_SUBMISSION.txt`, the report and a compact evidence summary. A draft without a public video URL also contains the MP4. Use `--include-mp4` during links if the portal's actual size allowance permits. Check `submission/completion.json` for the measured ZIP size, content digests, page count and duration. The final package is `submission/outlier_Backed_EnCode2027.zip`. ZIP and video remain outside Git. The second release commit publishes the report, script, subtitles, verified links and completion metadata. Check `release_status.json` before submitting.

## How to reproduce the visual deliverables

- `scripts/release_report.py` is the editable presentation source. It renders five fixed-size landscape pages, checks text bounds, embeds the INR-capable fonts and exports each page to PNG for inspection. Aggregate results include losses and ties. Coverage is empirical. The post-selection campaign range has a separate scenario interpretation.
- `scripts/capture.ts` drives Playwright through the running product. `scripts/release_video.py` uses the computed decision values for the caption track and ffmpeg renders the captured UI with that track below it. ffprobe validates the H.264 stream, frame dimensions and 120-second duration.
- `scripts/release_publish.py` builds the ZIP from a file allow-list and checks its contents. No raw IDs, notebook outputs, keys, original creative, cached embeddings, browser binaries or model weights are copied into the submission archive.
