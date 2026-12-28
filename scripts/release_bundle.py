"""Fail-closed import for the single anonymous training bundle."""
from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SMTPD = "1c7647f513d69c5926319bc690004b5efabd6f058938c741a81c979cd84a1ed5"
FILES = frozenset("""
manifest.json data_readiness.json feature_schema.json models/model.json
calibration.json scenario_model.json creator_snapshots.json evidence.json metrics.json
evaluation/predictions.parquet evaluation/llm_baseline.jsonl evaluation/replay_results.json
evaluation/ablations.json parity/python_reference.json figures/coverage.png
DATA_CARD.md MODEL_CARD.md LIMITATIONS.md
""".split())
REQUIRED = """preparation training calibration temporal_test creator_average llm_baseline
interval_check portfolio_replay export""".split()
IDENTITY = re.compile(
    r"youtube\.com/(?:@|watch|channel|user|c/|shorts/)|youtu\.be/|ytimg\.com|"
    r"googleusercontent\.com|(?:AIza|ghp_|sk-)[\w-]{18,}|@[\w.-]{2,}|"
    r'["\x27](?:user_url|user_image|user_id|video_url|video_cover|video_id|channelId|'
    r'title|description|caption|handle|api_key|display_name|channel_name)["\x27]\s*:',
    re.IGNORECASE,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique_keys(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "Duplicate JSON key")
    return data


def parse(text):
    def reject(value):
        raise ValueError("Non-finite JSON value")
    return json.loads(text, object_pairs_hook=unique_keys, parse_constant=reject)


def read(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def scan(text, source):
    require(not IDENTITY.search(text), f"Possible identity or credential in {source}")


def unpack(archive, dest):
    """Accept only known files. Do not use the archive to choose filesystem paths."""
    require(Path(archive).stat().st_size <= 128 << 20, "Archive too large")
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        require(len(members) == len(FILES) and set(bundle.namelist()) == FILES,
                "Unexpected, duplicate, missing or unsafe bundle path")
        require(sum(i.file_size for i in members) <= 256 << 20, "Expanded bundle too large")
        for info in members:
            mode = info.external_attr >> 16
            require(info.orig_filename == info.filename and stat.S_IFMT(mode) in (0, stat.S_IFREG)
                    and not mode & 0o111 and not info.flag_bits & 1
                    and info.file_size <= 64 << 20
                    and info.compress_type in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED),
                    "Unsupported permissions, size or encoding")
            target = dest / info.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out)


def moment(value):
    dt = datetime.fromisoformat(str(value))
    require(dt.utcoffset() is not None, "Naive timestamp")
    return dt


def check_time(manifest):
    train, tune, cal, test = (manifest["splits"][key] for key in ("train", "tune", "calibration", "test"))
    for split in (train, tune, cal, test):
        require(split["n"] >= split["creators"] > 0 and
                moment(split["start"]) <= min(moment(split["end"]), moment(split["labels_mature_at"])),
                "Invalid split support or dates")
    require(all(moment(a["end"]) < moment(b["start"]) for a, b in
                ((train, tune), (tune, cal), (cal, test))), "Non-chronological decisions")
    require(moment(train["labels_mature_at"]) <= moment(tune["start"])
            and moment(tune["labels_mature_at"]) <= moment(manifest["fit_available_at"])
            <= moment(cal["start"])
            and moment(cal["labels_mature_at"]) <= moment(manifest["calibration_available_at"])
            <= moment(test["start"]), "Overlapping or immature temporal windows")


def check_scores(frame, scores):
    for key, col in (("model", "mean"), ("average", "average"),
                     ("llm", "llm") if "llm" in scores else ("ridge", "ridge")):
        values = frame[col].to_numpy(float)
        actual = frame["actual"].to_numpy(float)
        require(len(frame) == scores[key]["n"] > 0, "Metric support differs")
        diff = np.log1p(actual) - np.log1p(values)
        for field, expected in (("mae", np.abs(actual - values).mean()),
                                ("log_mae", np.abs(diff).mean()),
                                ("rmsle", np.sqrt(np.square(diff).mean()))):
            require(math.isclose(scores[key][field], expected, abs_tol=1e-6, rel_tol=1e-6),
                    f"Unreconciled {key} {field}")


def check_evaluations(path, metrics, manifest, fixture):
    source = path / "evaluation/predictions.parquet"
    meta = pq.read_metadata(source)
    require(meta.num_rows == manifest["splits"]["test"]["n"] <= 300_000 and
            sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups)) <= 128 << 20,
            "Inconsistent prediction size")
    frame = pd.read_parquet(source)
    require(set(frame.columns) == set("""event_id alias decision_at topic history_count
        label_available_at actual mean median lower upper average ridge llm""".split()),
        "Prediction columns differ")
    for key in ("event_id", "alias", "topic"):
        scan(" ".join(map(str, frame[key].unique())), "predictions")
    require(frame["alias"].str.fullmatch(r"C\d{3,}").all() and frame["event_id"].is_unique,
            "Prediction aliases or events invalid")
    if not fixture:
        require(frame["event_id"].str.fullmatch("[a-f0-9]{20}").all()
                and set(frame.topic) <= set(read(path / "data_readiness.json")["topic_mapping"].values()) | {"other"},
                "Non-anonymous prediction grouping")
    test = manifest["splits"]["test"]
    when = pd.to_datetime(frame["decision_at"], utc=True, format="ISO8601")
    mature = pd.to_datetime(frame["label_available_at"], utc=True, format="ISO8601")
    require(when.between(moment(test["start"]), moment(test["end"])).all() and
            (mature >= when + pd.Timedelta(days=8)).all() and
            (mature <= moment(test["labels_mature_at"])).all(), "Invalid test labels or decisions")
    vals = frame[["actual", "mean", "median", "lower", "upper", "average", "ridge"]].to_numpy(float)
    require(np.isfinite(vals).all() and (vals >= 0).all() and
            (frame.lower <= frame.upper).all(), "Non-numeric outcome or inverted interval")
    check_scores(frame, metrics["full"])
    interval = metrics["interval"]
    require(interval["n"] == len(frame) and interval["nominal"] == 0.8 and
            math.isclose(interval["coverage"], frame.actual.between(frame.lower, frame.upper).mean(),
                         abs_tol=1e-6) and
            math.isclose(interval["width"], (frame.upper - frame.lower).mean(), abs_tol=1e-6, rel_tol=1e-6),
            "Interval metrics differ from predictions")
    lines = (path / "evaluation/llm_baseline.jsonl").read_text(encoding="utf-8").splitlines()
    attempts = [parse(line) for line in lines if line.strip()]
    for attempt in attempts:
        scan(json.dumps(attempt, ensure_ascii=False), "LLM baseline")
    if fixture:
        require(not attempts and not metrics.get("common"), "Fixture claims measured Gemini results")
        return
    status = metrics["llm"]
    common = frame.dropna(subset=["llm"]).set_index("event_id")
    require(status["status"] == "complete" and 0 < len(common) == status["completed"] and
            len(attempts) == status["requested"] == status["completed"] + status["failed"] and
            len(set(a["event_id"] for a in attempts)) == len(attempts) and
            set(a["event_id"] for a in attempts) <= set(frame["event_id"]), "Incomplete LLM baseline")
    features = read(path / "feature_schema.json")["names"]
    for row in attempts:
        event = row["event_id"]
        require((row["status"] == "complete") == (event in common.index) and row["model"] == status["model"]
                and row["prompt"] and 1 <= row["attempts"] <= 2,
                "LLM attempt mismatch")
        packet = parse(row["prompt"].split("\n")[-1])
        require(set(packet) == {"window_days", "prior_topic", "mature_day7_oldest_first",
                               "five_post_average_or_frozen_prior", "history_features"} and
                set(packet["history_features"]) == set(features), "Invalid Gemini evidence packet")
        if event in common.index:
            require(row["guess"] >= 0 and math.isclose(row["guess"], common.loc[event, "llm"]) and
                    re.fullmatch("[a-f0-9]{64}", row["response_hash"]), "Invalid LLM response evidence")
    check_scores(common, metrics["common"])


def check_replay(path, metrics):
    replay = read(path / "evaluation/replay_results.json")
    require(replay["status"] == "complete" and metrics["replay"] == replay["summary"],
            "Incomplete allocation replay")
    for budget in (1_000_000, 600_000):
        reference = None
        for policy in ("downside", "point", "recent", "followers", "no_trend", "no_review"):
            group = [r for r in replay["rows"] if r["policy"] == policy and r["budget"] == budget]
            summary = [r for r in replay["summary"] if r["policy"] == policy and r["budget"] == budget]
            require(group and len(summary) == 1 and summary[0]["n"] == len(group),
                    "Missing policy, budget or cutoff")
            periods = {row["as_of"] for row in group}
            if reference is None:
                reference = periods
            require(periods == reference and len(group) == len(periods), "Unmatched replay cutoffs")
            for row in group:
                require(row["selected"] == len(set(row["aliases"])) == sum(row["statuses"].values())
                        and 0 <= row["observed"] <= row["selected"]
                        and row["statuses"].get("right_censored", 0) == 0
                        and 0 <= row["spend"] <= budget and row["unspent"] == budget - row["spend"]
                        and row["views"] >= 0 and all(re.fullmatch(r"C\d{3,}", x) for x in row["aliases"]),
                        "Invalid replay row")
            for key in ("views", "spend"):
                require(math.isclose(summary[0][key], sum(row[key] for row in group), abs_tol=1e-6),
                        "Unreconciled replay total")


def validate(path, *, fixture=False):
    """Called both on untrusted ZIP contents and again for subsequent release phases."""
    from backed_ml.compat import hashes
    require({p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()} == FILES,
            "Unexpected or missing files")
    require(not any(p.is_symlink() for p in path.rglob("*")), "Symlinks not allowed")
    manifest = read(path / "manifest.json")
    require(manifest["version"] == 1 and manifest["target"] == "views_day_7" and
            manifest["origin"] == ("development" if fixture else "SMTPD"), "Origin, version or target mismatch")
    checksums = manifest["checksums"]
    require(set(checksums) == FILES - {"manifest.json"}, "Incomplete checksums")
    for name, sha in checksums.items():
        require(digest(path / name) == sha, f"Checksum mismatch in {name}")
    for name in FILES:
        item = path / name
        if name.endswith((".json", ".md")):
            text = item.read_text(encoding="utf-8")
            require(text.strip(), f"Empty {name}")
            if name.endswith(".json"):
                data = parse(text)
                require(isinstance(data, (dict, list)) and data, f"Invalid {name}")
                text = json.dumps(data, ensure_ascii=False)
            scan(text, name)
    with Image.open(path / "figures/coverage.png") as image:
        require(image.format == "PNG" and image.width * image.height <= 12_000_000, "Invalid figure")
        image.verify()
    if not fixture:
        require(manifest["dataset_sha256"] == SMTPD, "Unexpected source checksum")
        readiness = read(path / "data_readiness.json")
        counts = readiness["counts"]
        require(readiness["status"] == "complete" and readiness["source_sha256"] == SMTPD
                and readiness["target_days"] == 7 and readiness["lag_days"] == 1
                and readiness["window_days"] == manifest["event_window_days"] > 0
                and readiness["leakage_audit"]["feature_time_violations"] == 0
                and counts["cohort"] >= counts["public"] == readiness["availability"]["status_counts"]["public"] > 0
                and counts["raw_rows"] == 282_481 and counts["conflicts"] == 197,
                "Missing real hydration or incompatible data audit")
        require(all(manifest["stages"].get(key) == "complete" for key in REQUIRED),
                "Incomplete required stage")
        sha = manifest["code_sha"]
        require(re.fullmatch("[a-f0-9]{40}", sha) and
                subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=ROOT).returncode == 0,
                "Training code SHA missing from repository history")
        require(subprocess.run(["git", "diff", "--quiet", sha, "--", "ml", "lib/engine", "scripts/replay.ts",
                    "scripts/release_bundle.py", "package*.json", "pyproject.toml", "requirements.txt",
                    "configs/training.json"], cwd=ROOT).returncode == 0, "Training sources differ from declared SHA")
        local = hashes(ROOT)
        require(all(local[key] == manifest[key] for key in ("training_hash", "config_hash")),
                "Training scripts or configuration changed since training")
    metrics = read(path / "metrics.json")
    require(manifest["model_version"] == checksums["models/model.json"][:16] and
            read(path / "models/model.json")["features"] == read(path / "feature_schema.json")["names"],
            "Model version or feature order mismatch")
    require(metrics["splits"] == manifest["splits"], "Metrics and manifest splits differ")
    check_time(manifest)
    check_evaluations(path, metrics, manifest, fixture)
    check_replay(path, metrics)
    calibration = read(path / "calibration.json")
    scenario = read(path / "scenario_model.json")
    require(calibration["nominal"] == .8 and calibration["support"] >= 4 and
            calibration["correction"] >= 0 and scenario["method"] == "log1p_residual" and
            len(scenario["residuals"]) == len(scenario["groups"]) > 0 and
            all(moment(obj["available_at"]) <= moment(manifest["splits"]["test"]["start"])
                for obj in (calibration, scenario)), "Invalid or late calibration")
    return manifest, metrics


@contextlib.contextmanager
def installing(candidate: Path, target: Path):
    """Move only validated same-volume directories. Roll back on *any* gate failure."""
    require(candidate.resolve().is_relative_to(target.parent.resolve()), "Stage outside artifact directory")
    require(not target.is_symlink(), "Refusing to replace symlink")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".import-") as recovery:
        previous = Path(recovery) / "previous"
        if target.exists():
            os.replace(target, previous)
        try:
            os.replace(candidate, target)
            yield
        except BaseException:
            if target.exists():
                os.replace(target, candidate)
            if previous.exists():
                os.replace(previous, target)
            raise
