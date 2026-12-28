"""Research unit tests. Run as a script for the explicit outside-checkout bootstrap test."""
from __future__ import annotations

import json
import os
from pathlib import Path
from dataclasses import replace
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks/01_backed_train_evaluate_export.ipynb"


def bootstrap(repo, sha):
    """Execute the notebook's actual setup cells in a new directory, then use synthetic events."""
    blocks = {cell["id"]: "".join(cell["source"]) for cell in
              json.loads(NOTEBOOK.read_text(encoding="utf8"))["cells"]}
    with tempfile.TemporaryDirectory(prefix="backed-bootstrap-") as scratch:
        target = Path(scratch)
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        # Preflight checks credential presence only. The fixture never sends any API requests.
        env.update(YOUTUBE_API_KEY="unused", GEMINI_API_KEY="unused")
        source = "\n\n".join([
            blocks["config"],
            f"OUTPUT_ROOT = {scratch!r}\nDATA_ROOT = {str(target / 'input')!r}",
            f"REPO_URL = {repo!r}\nREPO_COMMIT = {sha!r}",
            blocks["preflight"], blocks["checkout"], blocks["install"],
            'run([python, "-m", "backed_ml.fixture", "--out", work/"demo"], cwd=checkout, env=runtime)',
            'run([npm, "run", "parity", "--", work/"demo/bundle"], cwd=checkout, env=runtime)',
        ])
        script = target / "bootstrap.py"
        script.write_text(source, encoding="utf8")
        subprocess.run([sys.executable, "-X", "utf8", str(script)], cwd=target, env=env, check=True)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "--bootstrap":
        raise SystemExit("Usage: python tests/test_training.py --bootstrap REPO_URL FULL_SHA")
    bootstrap(sys.argv[2], sys.argv[3])
    raise SystemExit(0)


import numpy as np
import pandas as pd
import pytest
import lightgbm as lgb

from backed_ml import evaluation as ev
from backed_ml.compat import hashes
from backed_ml.fixture import fixture_data
from backed_ml.pipeline import npm_run, replay_input, write
from backed_ml.training import (X, y, calibrate, export_node, fit, order_statistic,
                                project_text, references, split_events)


def test_notebook_is_standalone_and_config_matches():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf8"))
    assert nb["nbformat"] == 4
    cells = {c["id"]: "".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"}
    for key, code in cells.items():
        compile(code, f"<{key}>", "exec")
    cfg = {}
    exec(cells["config"], cfg)
    assert cfg["CONFIG_HASH"] == hashes(ROOT)["config_hash"]
    assert all(cfg[k] == v for k, v in json.loads(
        (ROOT/"configs/training.json").read_text(encoding="utf8")).items())
    assert not any(c.get("outputs") for c in nb["cells"])
    assert "backed_ml" not in "".join(cells[k] for k in ["config", "preflight", "checkout"])
    assert cells["install"].index("requirements.txt") < cells["install"].index("from backed_ml")


def test_order_stat_and_interval():
    assert order_statistic([2, 7, 3, 4]) == 7
    assert order_statistic(np.arange(10)) == 8
    with pytest.raises(ValueError, match="Insufficient"):
        order_statistic([0, 0, 0])
    frame = pd.DataFrame(dict(actual=[10, 40], lower=[5, 5], upper=[10, 30]))
    out = ev.interval(frame)
    assert out["coverage"] == .5 and out["width"] == 15 and out["score"] == 65


def test_event_integrity():
    rows, _, _ = fixture_data()
    parts, _ = split_events(rows)
    first, last = parts["calibration"][0], parts["test"][0]
    original = first["target_id"]
    first["target_id"] = last["target_id"]
    with pytest.raises(ValueError, match="reused"):
        split_events(rows)
    first["target_id"] = original
    first["label_available_at"] = last["label_available_at"]
    with pytest.raises(ValueError, match="Immature"):
        split_events(rows)
    first["latest_feature_available_at"] = first["published_at"]
    with pytest.raises(ValueError, match="late feature"):
        split_events(rows)


def test_train_only_projection():
    rows, _, names = fixture_data()
    for e in rows:
        e["features"] += [float(e["partition"] == "test"), float(e["history_count"])]
    _, stats = project_text(rows, [*names, "embedding_0", "embedding_1"], 2027)
    assert stats["components"] == 2
    # Zero variance on the first embedding dimension during training.
    assert np.allclose(np.abs(X(rows)[-1, -1]), 1)


@pytest.fixture(scope="module")
def experiment():
    events, _, names = fixture_data()
    parts, _ = split_events(events)
    estimator = fit(parts["train"], parts["tune"], 2027)
    return events, parts, estimator, names


def test_model_frozen_replay_unobserved_and_parity(experiment):
    events, parts, frozen, names = experiment
    exported = frozen.export(names)
    correction, scenario = calibrate(frozen, parts["calibration"], 9)
    assert len(scenario["residuals"]) == len(parts["calibration"])
    assert scenario["available_at"] < parts["test"][0]["decision_at"]
    samples = references(frozen, correction, parts["test"])
    assert len(samples["cases"]) == 5
    assert all(c["lower"] <= c["median"] <= c["upper"] for c in samples["cases"])
    catalog, inputs = replay_input(events, frozen, correction)
    assert any(e["actual"] is None for e in inputs["cutoffs"][0]["creators"])
    assert not any("actual" in e or "status" in e for e in catalog["creators"])
    assert exported == frozen.export(names)
    assert frozen.ridge.export()["model_kind"] == "linear"
    with pytest.raises(ValueError, match="Unsupported"):
        export_node({"decision_type": "==", "missing_type": "NaN"})


@pytest.mark.skipif(not (ROOT / "node_modules/tsx").is_dir(), reason="npm ci required for parity")
def test_typescript_matches_both_supervised_head_types(experiment, tmp_path):
    events, parts, fitted, names = experiment
    train = parts["train"]
    tree = lgb.train(dict(verbosity=-1, num_threads=2, objective="tweedie", num_leaves=7),
                     lgb.Dataset(X(train), label=y(train)), num_boost_round=12)
    for point in [tree, fitted.ridge]:
        frozen = replace(fitted, point=point)
        cal, shocks = calibrate(frozen, parts["calibration"], 2027)
        write(tmp_path / "manifest.json", dict(version=1, origin="development", stages={},
              code_sha="development", model_version="test", dataset_sha256="development"))
        write(tmp_path / "models/model.json", frozen.export(names))
        write(tmp_path / "creator_snapshots.json", replay_input(events, frozen, cal)[0])
        write(tmp_path / "calibration.json", cal)
        write(tmp_path / "scenario_model.json", shocks)
        write(tmp_path / "parity/python_reference.json", references(frozen, cal, parts["test"]))
        npm_run("parity", (tmp_path,), time.monotonic() + 60)


def test_anonymous_sampling_and_same_success_set(experiment, tmp_path, monkeypatch):
    _, parts, frozen, names = experiment
    test = parts["test"]
    cfg = dict(GEMINI_MODEL="gemini-3.1-flash-lite", SEED=3, LLM_BASELINE_SAMPLE_SIZE=4, LLM_RPM=1)
    packets = ev.preregister(test, names, 14, cfg, tmp_path)
    altered = [dict(e, views=123456789, published_at="secret", alias="forbidden") for e in test]
    assert packets == ev.preregister(altered, names, 14, cfg, tmp_path)
    assert all("123456789" not in p["prompt"] and "forbidden" not in p["prompt"] for p in packets)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert all(p["attempts"] == 0 for p in ev.baseline(packets, tmp_path, time.monotonic()+100, 1))
    monkeypatch.setenv("GEMINI_API_KEY", "unused")
    monkeypatch.setattr(ev.time, "sleep", lambda s: None)

    def mock(p, key):
        if p == packets[0]:
            return "invalid_response", None, "0"*64
        return "complete", 7.0, "1"*64

    calls = ev.baseline(packets, tmp_path, time.monotonic()+1000, 10, call=mock)
    assert calls[0]["attempts"] == 2
    assert ev.baseline(packets, tmp_path, time.monotonic()+1000, 10,
                       call=lambda *_: pytest.fail("cache miss")) == calls
    cal, _ = calibrate(frozen, parts["calibration"], 3)
    df, stats = ev.evaluate(frozen, cal, test, parts["train"], calls, "mock", 3, False)
    assert stats["full"]["model"]["n"] == len(df) == len(test)
    assert all(s["n"] == 3 for s in stats["common"].values())
    assert stats["llm"]["failed"] == 1


def test_response_validation_and_quota(monkeypatch):
    class Reply:
        status_code = 200
        content = b"redacted"

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": self.text}]}}]}

    r = Reply()
    monkeypatch.setattr(ev.requests, "post", lambda *args, **kwargs: r)
    p = dict(model="gemini-3.1-flash-lite", prompt="anonymous", settings=ev.SETTINGS)
    for invalid in ('{"views": -1}', '{"views": true}', '{"views": "1"}', '{"views": NaN}', '[]'):
        r.text = invalid
        assert ev.call_gemini(p, "unused")[0] == "invalid_response"
    r.text = '{"views": 42}'
    assert ev.call_gemini(p, "unused")[:2] == ("complete", 42)
    r.status_code = 429
    assert ev.call_gemini(p, "unused")[0] == "http_429"
