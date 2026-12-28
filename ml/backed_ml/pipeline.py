"""Offline entry point. The only public handoff is backed_artifacts.zip."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone

from .compat import hashes
from .evaluation import baseline, encode, evaluate, preregister
from .training import (OBSERVED, X, calibrate, fit, project_text, references,
                       split_events)

ROOT = Path(__file__).resolve().parents[2]
LIMITS = """Forecasts describe earlier organic posting patterns conditional on an observed post.
Actual sponsor effects, delivery, new briefs and targeting by age or geography remain unvalidated.
The source uses daily observations, so Day 7 is not an exact rolling 168-hour reach measure.
Authors curated complete trajectories and removed outliers. Public-status hydration happens later.
Filtering repeated creators retrospectively and retaining available records can induce selection bias.
Archived creative fields could have changed after publication. The metadata model uses no future creative.
Subscriber rank is archived, with snapshot timing unknown. Prices and availability are simulated.
An absent later post in this sample does not prove non-delivery. Replay is observational.
Drift and dependence can invalidate exchangeability. Coverage is empirical on a historical test.
Portfolio bounds are shock scenarios. They have no calibrated campaign coverage guarantee.
Pseudonyms reduce exposure but do not guarantee irreversible anonymization.
"""


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(encode(data) + "\n", encoding="utf8", newline="\n")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot(e):
    return dict(alias=e["alias"], features=e["features"], history=e["recent"],
                count=e["history_count"], topic=e["topic"], trend=e["trend"],
                rank=e["subscriber_rank"], rank_low=e["subscriber_rank_low"],
                latest=e["latest_feature_available_at"], repeated=e["repeated_fraction"] >= 0.5)


def replay_input(events, model, cal):
    """Do not filter the selector to creators known to subsequently post."""
    by_date = {}
    for e in events:
        # No rank imputation for the follower comparison. Exclude from every arm equally.
        if e["partition"] == "test" and e["history_count"] > 0 and e["subscriber_rank"] is not None:
            by_date.setdefault(e["decision_at"], []).append(e)
    cutoffs = []
    live = None
    for date in sorted(by_date):
        group = sorted(by_date[date], key=lambda e: e["alias"])
        if any(e["status"] == "right_censored" for e in group):
            continue
        avg, _, low, _ = model.predict(X(group), cal["correction"])
        creators, catalog, support = [], [], {}
        for e, m, l in zip(group, avg, low, strict=True):
            s = snapshot(e)
            creators.append({**s, "mean": float(m), "lower": float(l),
                             "actual": e["views"], "status": e["status"]})
            topic = e["topic"]
            if support.get(topic, 0) < 30:
                catalog.append(s)
                support[topic] = support.get(topic, 0) + 1
        if creators:
            cutoffs.append(dict(as_of=date, creators=creators))
        if live is None:
            live = dict(as_of=date, creators=catalog)
    if not cutoffs:
        raise ValueError("No eligible complete replay window")
    return live, dict(cutoffs=cutoffs)


def npm_run(task, args, deadline):
    npm = shutil.which("npm")
    if not npm:
        raise RuntimeError("Node 22 with npm required for the common allocation engine")
    clean = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "YOUTUBE_API_KEY")}
    subprocess.run([npm, "run", task, "--", *map(str, args)],
                   check=True, cwd=ROOT, env=clean, timeout=max(1, deadline-time.monotonic()))


def replay(data, dest, deadline):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "replay.json"
        write(source, data)
        npm_run("replay", (source, dest), deadline)
    return json.loads(dest.read_text(encoding="utf8"))


def cards(folder, metrics, readiness, manifest, fixture):
    from matplotlib.figure import Figure
    label = "DEVELOPMENT FIXTURE • Synthetic data" if fixture else "SMTPD • Later temporal test"
    i = metrics["interval"]
    fig = Figure(figsize=(6, 2.3), layout="constrained")
    ax = fig.subplots()
    ax.barh(["Observed", "Nominal"], [i["coverage"], 0.8], color=["#137066", "#c3d19e"])
    ax.set(xlim=(0, 1), title=label, xlabel=f"Day 7 individual coverage (n = {i['n']})")
    (folder / "figures").mkdir(exist_ok=True)
    fig.savefig(folder / "figures/coverage.png", dpi=150)
    n = readiness["counts"]
    (folder / "DATA_CARD.md").write_text(
        f"# {label}\n\nSource digest `{manifest['dataset_sha256']}`.\n\n"
        f"Public-status cohort {n['public']:,} of {n['cohort']:,} posts. "
        f"Next-post observation window {readiness['window_days']} days. "
        "Label lag one day after the source's Day 7 observation. Dates and attrition in "
        "data_readiness.json. See docs/DATA.md for provenance and retention.\n\n"
        "Xu et al., SMTPD, CVPR 2025, https://arxiv.org/abs/2503.04446. "
        "Dataset card metadata declares Apache-2.0. The incomplete template leaves usage caveats. "
        "No rights to use creator media for advertising are implied.\n", encoding="utf8", newline="\n")
    s = metrics["full"]
    (folder / "MODEL_CARD.md").write_text(
        f"# {label}\n\nSelected {manifest['selection']['winner']} by tuning RMSE. "
        f"On {i['n']:,} observed test posts the mean head MAE was {s['model']['mae']:,.1f} views "
        f"and recent-average MAE was {s['average']['mae']:,.1f}. Individual coverage "
        f"{i['coverage']:.1%} versus nominal 80%, mean width {i['width']:,.1f} views. "
        f"Gemini common subset {metrics['llm']['completed']} of {metrics['llm']['requested']} requested. "
        "Inspect metrics.json for slices, common-set scores, and uncertainty. "
        "See docs/MODEL.md for links, transforms and limitations.\n", encoding="utf8", newline="\n")
    (folder / "LIMITATIONS.md").write_text(f"# {label}\n\n{LIMITS}", encoding="utf8", newline="\n")


def build(events, readiness, names, config, output, started, *, fixture=False):
    deadline = started + config["MAX_RUN_MINUTES"] * 60
    seed = config["SEED"]
    output.mkdir(parents=True, exist_ok=True)
    stages = {key: "incomplete" for key in ("training", "calibration", "llm_baseline",
              "temporal_test", "creator_average", "interval_check", "portfolio_replay", "export")}
    stages.update(preparation=readiness["status"], text_fusion="skipped_optional",
                  vision="skipped_optional")

    def checkpoint(stage=None, status="complete"):
        if stage:
            stages[stage] = status
        write(output / "stages.json", stages)
        if time.monotonic() >= deadline:
            raise TimeoutError("Configured time budget exhausted. Mount private output and resume.")

    checkpoint()
    if stages["preparation"] != "complete":
        write(output / "data_readiness.json", readiness)
        raise RuntimeError("Preparation blocked. Inspect data_readiness.json in private output.")
    parts, splits = split_events(events)
    names, projection = project_text(events, names, seed)
    if projection:
        checkpoint("text_fusion")
    elif config["MODE"] != "metadata":
        raise ValueError("Missing requested text features")
    private = output / "backed_private" / "gemini"
    packets = [] if fixture else preregister(parts["test"], names, readiness["window_days"],
                                             config, private)
    frozen = fit(parts["train"], parts["tune"], seed)
    model = frozen.export(names)
    checkpoint("training")
    cal, scenario = calibrate(frozen, parts["calibration"], seed)
    checkpoint("calibration")
    calls = [] if fixture else baseline(packets, private, deadline, config["LLM_RPM"])
    llm_status = ("skipped_optional" if fixture else "complete" if
                  any(p["status"] == "complete" for p in calls) and all(p["attempts"] for p in calls)
                  else "blocked_required")
    checkpoint("llm_baseline", llm_status)
    if llm_status == "blocked_required":
        raise RuntimeError("Gemini baseline incomplete. Check key, model and free quota. Resume with private output.")
    # No test score is computed until selection, calibration and sample membership are fixed.
    frame, metrics = evaluate(frozen, cal, parts["test"], parts["train"], calls,
                              config["GEMINI_MODEL"], seed, fixture)
    metrics["splits"] = splits
    stages.update(temporal_test="complete", creator_average="complete", interval_check="complete")
    checkpoint()
    catalog, inputs = replay_input(events, frozen, cal)
    dest = output / "bundle"
    ev = dest / "evaluation"
    ev.mkdir(parents=True, exist_ok=True)
    results = replay(inputs, ev / "replay_results.json", deadline)
    checkpoint("portfolio_replay", results["status"])
    if stages["portfolio_replay"] != "complete":
        raise RuntimeError("Insufficient replay support")
    metrics["replay"] = results["summary"]
    metrics["unranked_replay_exclusions"] = sum(
        e["partition"] == "test" and e["history_count"] > 0 and e.get("subscriber_rank") is None
        for e in events)
    ablations = {"policies": results["summary"], "tune": frozen.selection, "text": projection}
    if projection:
        # Matched rows, training-only metadata fit. Never promote based on this comparison.
        from .evaluation import scores
        from .training import y
        def strip(group):
            return [dict(e, features=e["features"][:-projection["components"]]) for e in group]
        base = fit(strip(parts["train"]), strip(parts["tune"]), seed)
        ablations["matched_metadata"] = scores(y(parts["test"]), base.point.predict(X(strip(parts["test"]))))
        ablations["matched_fusion"] = metrics["full"]["model"]
    write(ev / "ablations.json", ablations)
    frame.to_parquet(ev / "predictions.parquet", index=False)
    (ev / "llm_baseline.jsonl").write_text("".join(encode(c)+"\n" for c in calls),
                                           encoding="utf8", newline="\n")
    write(dest / "creator_snapshots.json", catalog)
    write(dest / "models/model.json", model)
    write(dest / "data_readiness.json", readiness)
    write(dest / "feature_schema.json", dict(version=1, names=names, projection=projection,
          missing="null", trees="numeric <= left, m controls missing. Initial score in first tree.",
          linear="training median imputation, standardization folded into coefficients",
          links="exp for Tweedie, nonnegative expm1 for smeared Ridge, sorted log1p quantiles"))
    write(dest / "metrics.json", metrics)
    write(dest / "calibration.json", cal)
    write(dest / "scenario_model.json", scenario)
    write(dest / "parity/python_reference.json", references(frozen, cal, parts["calibration"]))
    write(dest / "evidence.json", {
        "scope": "First complete test cutoff. First 30 aliases per topic with mature history and archived rank.",
        "as_of": catalog["as_of"], "source": "development" if fixture else "SMTPD",
        "supported_history": [{"alias": e["alias"], "trend_support": e["trend_support"],
                               "mature_at": e["latest_feature_available_at"]}
                              for e in events if e["decision_at"] == catalog["as_of"]
                              and e["alias"] in {s["alias"] for s in catalog["creators"]}],
        "limitations": LIMITS})
    if frozen.export(names) != model:
        raise ValueError("Frozen model changed")
    checkpoint("export")
    manifest = dict(version=1, origin="development" if fixture else "SMTPD",
                    code_sha=config["REPO_COMMIT"], **hashes(ROOT),
                    dataset_sha256=readiness["source_sha256"], target="views_day_7",
                    stages=stages, splits=splits, fit_available_at=splits["tune"]["labels_mature_at"],
                    calibration_available_at=cal["available_at"], selection=frozen.selection,
                    calibration_support=cal["support"], encoder=readiness.get("encoder"),
                    model_version=sha(dest / "models/model.json")[:16],
                    settings={k: config[k] for k in json.loads((ROOT/"configs/training.json").read_text())},
                    event_window_days=readiness["window_days"], limitations=LIMITS,
                    hardware=dict(cpu=platform.machine(), threads=os.cpu_count(), system=platform.system()),
                    python=platform.python_version(), runtime_seconds=time.monotonic()-started,
                    versions={k: importlib.metadata.version(k) for k in
                              ("numpy", "pandas", "scikit-learn", "lightgbm", "pyarrow")},
                    completed_at=datetime.now(timezone.utc).isoformat())
    cards(dest, metrics, readiness, manifest, fixture)
    manifest["checksums"] = {p.relative_to(dest).as_posix(): sha(p) for p in dest.rglob("*")
                             if p.is_file() and p.name != "manifest.json"}
    write(dest / "manifest.json", manifest)
    # Apply the same privacy, metric consistency and compatibility gates as on import.
    sys.path.insert(0, str(ROOT / "scripts"))
    from release_bundle import validate
    validate(dest, fixture=fixture)
    npm_run("parity", (dest,), deadline)
    checkpoint("parity")
    write(dest / "manifest.json", manifest)
    archive = output / "backed_artifacts.zip"
    with zipfile.ZipFile(archive.with_suffix(".partial"), "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted([*manifest["checksums"], "manifest.json"]):
            z.write(dest / name, name)
    archive.with_suffix(".partial").replace(archive)
    return archive


def run(config):
    """Run from an editable install of the exact notebook checkout."""
    from .data import prepare
    started = time.monotonic()
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if actual != config["REPO_COMMIT"] or subprocess.run(
            ["git", "diff", "--quiet", "HEAD"], cwd=ROOT).returncode:
        raise ValueError("Checkout differs from training revision")
    if (config["TARGET_DAYS"], config["OBSERVATION_LAG_DAYS"]) != (7, 1):
        raise ValueError("Only the Day 7 target and one-day lag are implemented")
    if config["ENABLE_CV"]:
        raise ValueError("Original image embeddings are outside this release")
    output = Path(config["OUTPUT_ROOT"]).resolve()
    data = Path(config["DATA_ROOT"]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    old = output / "backed_artifacts.zip"
    if old.exists():
        old.replace(output / "backed_artifacts.previous.zip")
    stages = output / "stages.json"
    write(stages, {"preparation": "incomplete"})
    try:
        events, readiness, names = prepare(data, output / "bundle", config["MAX_PREP_REQUESTS"],
                                           config["SEED"], started + 60*config["MAX_RUN_MINUTES"],
                                           config["MODE"])
        return build(events, readiness, names, config, output, started)
    except Exception:
        status = json.loads(stages.read_text(encoding="utf8"))
        status["run"] = "failed" if "blocked_required" not in status.values() else "blocked_required"
        write(stages, status)
        raise


if __name__ == "__main__":
    print("Validated public archive", run(json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))))
