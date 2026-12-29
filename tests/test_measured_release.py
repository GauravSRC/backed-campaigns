"""Offline cross-checks for the recorded adaptive run. No provider calls."""
import ast
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import spearmanr

from backed_ml.compat import hashes

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifacts/production"


def read(path):
    return json.loads((BASE / path).read_text(encoding="utf-8"))


def test_recovery_source_and_window_support():
    nb = json.loads((ROOT / "notebooks/02_adaptive_calendar_recovery.ipynb").read_text(encoding="utf-8"))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["execution_count"] is None and not c["outputs"]
            compile("".join(c["source"]), c["id"], "exec")
    source = "".join(nb["cells"][-1]["source"])
    assert hashlib.sha256(source.encode()).hexdigest() == "943105c26977fa767a59355238ace968e954599779315e2062ca01c66f27cf1a"
    runner = next(ast.literal_eval(n.value) for n in ast.parse(source).body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "runner")
    compile(runner, "recovery", "exec")
    m = read("manifest.json")
    assert all(m[k] == v for k, v in hashes(ROOT).items())
    r = read("data_readiness.json")
    cal = r["calendar"]
    assert cal["multiple_calendar_runs"] and m["event_window_days"] == r["window_days"] == 7
    assert r["leakage_audit"]["feature_time_violations"] == 0
    last = None
    for key, n, floor in zip(("train", "tune", "calibration", "test"), (2, 1, 1, 2), (40, 8, 12, 10)):
        dates = [datetime.fromisoformat(d) for d in cal["selected_cutoffs"][key]]
        assert len(dates) == n
        assert dates == [datetime.fromisoformat(d) for d in r["splits"][key]["cutoffs"]]
        assert r["splits"][key]["observed"] - r["splits"][key]["cold_start_observed"] >= floor
        if last:
            assert dates[0] >= last + timedelta(days=15)
        assert all((b-a).days >= 7 for a, b in zip(dates, dates[1:]))
        for d in dates:
            assert all(cal["per_day"][(d.date()+timedelta(days=i)).isoformat()] > 0 for i in range(1, 8))
        last = dates[-1]


def test_held_out_predictions():
    df = pd.read_parquet(BASE / "evaluation/predictions.parquet")
    s = read("metrics.json")
    assert df.event_id.is_unique and len(df) == 4412
    assert len(df.dropna(subset=["llm"])) == s["llm"]["completed"] == 31
    for name, rows in (("full", df), ("common", df.dropna(subset=["llm"]))):
        for key, expected in s[name].items():
            a, b = rows.actual, rows["mean" if key == "model" else key]
            error = np.log1p(a) - np.log1p(b)
            actual = dict(n=len(rows), mae=(a-b).abs().mean(), log_mae=error.abs().mean(),
                          rmsle=np.sqrt((error**2).mean()), spearman=spearmanr(a, b).statistic)
            assert actual == pytest.approx(expected)
    hits = df.actual.between(df.lower, df.upper)
    assert hits.sum() == 3691 and hits.mean() == pytest.approx(s["interval"]["coverage"])
    assert (df.upper-df.lower).mean() == pytest.approx(s["interval"]["width"])
    assert (df["mean"] > df.upper).sum() == 3105


def test_observed_portfolios():
    data = read("evaluation/replay_results.json")
    scores = read("metrics.json")["replay"]
    assert scores == data["summary"]
    for score in scores:
        rows = [r for r in data["rows"] if r["budget"] == score["budget"] and r["policy"] == score["policy"]]
        assert len(rows) == len({r["as_of"] for r in rows}) == score["n"] == 2
        assert score["bootstrap_95"] is None
        for key in ("views", "spend"):
            assert sum(r[key] for r in rows) == pytest.approx(score[key])
        assert all(r["spend"] + r["unspent"] == r["budget"] for r in rows)
    for budget in (600000, 1000000):
        views = {s["policy"]: s["views"] for s in scores if s["budget"] == budget}
        assert views["recent"] > views["downside"] == views["no_trend"]
        assert (views["downside"] > views["followers"]) == (budget == 1000000)
