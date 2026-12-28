"""Constructed regression test only. No API calls or production origin option."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import time

import numpy as np

from .pipeline import ROOT, build
from .training import OBSERVED


def fixture_data():
    rng = np.random.default_rng(2027)
    rows = []
    names = ["log_recent_mean", "log_median", "history_count", "log_dispersion",
             "trend_7d", "prior_lifestyle"]
    splits = ["train"] * 5 + ["tune", "calibration", "test", "test"]
    names_by_id = ["lifestyle", "technology", "sports", "education", "gaming", "entertainment"]
    for k, split in enumerate(splits):
        cutoff = datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=k*28)
        for i in range(1, 81):
            topic = names_by_id[0 if i <= 30 else 1+(i-31)//10]
            n = 1 + (7*i) % 12
            scale = 14000 + (i*20831 % 132000)
            spread = 0.26 if i % 7 else 0.9
            history = np.round(rng.lognormal(np.log(scale), spread, min(10, n))).tolist()
            trend = [0.18, 0.09, -0.16, None, 0.14, -0.03][names_by_id.index(topic)]
            mean = float(np.mean(history[-5:]))
            features = [float(np.log1p(mean)), float(np.log1p(np.median(history))), n,
                        float(np.std(np.log1p(history))), trend, int(topic == "lifestyle")]
            observed = (i+k) % 8 != 0
            pub = cutoff + timedelta(days=1+i%13)
            views = float(round(rng.lognormal(np.log(scale*1.08), 0.4))) if observed else None
            rows.append(dict(event_id=f"F{k}-{i:03d}", alias=f"C{i:03d}", topic=topic,
                             decision_at=cutoff.isoformat(), history_count=n, recent=history,
                             features=features, recent_average=mean, partition=split, views=views,
                             status=OBSERVED if observed else "no_observed_post_with_complete_window",
                             label_available_at=(pub+timedelta(days=8)).isoformat() if observed else None,
                             published_at=pub.isoformat() if observed else None,
                             target_id=f"F{k}-{i:03d}" if observed else None,
                             latest_feature_available_at=(cutoff-timedelta(days=i%8)).isoformat(),
                             trend=trend, trend_support=35 if trend is not None else 1,
                             repeated_fraction=0.55 if i % 8 == 0 else 0.0,
                             subscriber_rank=(i*91 % 127)/127, subscriber_rank_low=(i*91 % 127)/130))
    readiness = dict(status="complete", origin="development", source_sha256="development",
                     window_days=14, counts={"cohort": len(rows), "public": len(rows)}, mode="metadata")
    return rows, readiness, names


def create(output):
    cfg = json.loads((ROOT / "configs/training.json").read_text(encoding="utf8"))
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    cfg["REPO_COMMIT"] = git.stdout.strip() if not git.returncode else "development"
    return build(*fixture_data(), cfg, Path(output).resolve(), time.monotonic(), fixture=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("private/fixture"))
    print("Development fixture only", create(parser.parse_args().out))
