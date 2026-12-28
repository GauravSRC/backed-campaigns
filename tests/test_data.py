"""Small, constructed software tests. No live quota or evaluation claims."""
from __future__ import annotations

import csv
import json
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from backed_ml import archive, data, features, hydration

EPOCH = datetime(2024, 1, 1, tzinfo=UTC)
DAY = timedelta(days=1)


def post(i, day, views=9.0, topic="gaming", title="rest"):
    return archive.Post(str(i), topic, title, float(day), views, EPOCH + day * DAY)


def row(i, group="https://www.youtube.com/channel/PRIVATE", title="test"):
    return [f"{i:011d}", "", "", group, "", "display", "Howto  Style", title, "", "",
            "1", "0", "0", "0", "0"] + ["1"] * 30


def test_checksum_schema_conflicting_ids_and_invalid_groups(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("bad header")
    with pytest.raises(ValueError, match="SHA"):
        archive.verify(path)
    with pytest.raises(ValueError, match="header"):
        archive.read_archive(path, 42)
    rows = [row(i) for i in range(6)] + [row(1), row(0, title="conflict"), row(0)]
    rows += [row(i, "/") for i in range(6, 11)]
    with path.open("w", newline="") as f:
        csv.writer(f).writerows([archive.HEADER, *rows])
    groups, counts = archive.read_archive(path, 42)
    assert list(groups) == ["C001"]
    assert len(groups["C001"]) == 5 and groups["C001"][0].views == 7
    assert counts["conflicts"] == 1 and counts["invalid_group_posts"] == 5
    assert not any(p.video == row(0)[0] for p in groups["C001"])
    assert archive.sanitize("Display @PRIVATE https://invalid.test test", "Display") == "test"


def test_score_transform_and_trajectory_guard():
    assert np.allclose(archive.counts_from_scores(np.full(30, 2.0)), np.arange(1, 31) * 3)
    for corrupt in (-1, 5, float("nan"), float("inf")):
        values = np.ones(30)
        values[1] = corrupt
        with pytest.raises(ValueError):
            archive.counts_from_scores(values)


def test_cache_quota_missing_and_resume(tmp_path, monkeypatch):
    ids = list(map(str, range(51)))
    monkeypatch.setenv("YOUTUBE_API_KEY", "private")
    sizes = []

    class Reply:
        status_code = 200
        content = b"test"

        def json(self):
            return {"items": [{"id": self.first, "status": {"privacyStatus": "public"},
                               "snippet": {"publishedAt": "2024-01-01T01:00:00+01:00"}}]}

    def get(url, params, **kwargs):
        assert "private" not in str(params) and "private" not in url
        assert "statistics" not in params["part"] and "title" not in params["fields"]
        raw = params["id"].split(",")
        sizes.append(len(raw))
        reply = Reply()
        reply.first = raw[0]
        return reply

    monkeypatch.setattr(hydration.requests, "get", get)
    path = tmp_path / "dates.sqlite"
    first = hydration.Hydrator(path, hydration.Budget(1, None))
    with pytest.raises(hydration.Halt, match="budget"):
        first.hydrate(ids)
    first.close()
    second = hydration.Hydrator(path, hydration.Budget(3, None))
    second.hydrate(ids)
    assert sizes == [50, 1]
    assert second.cache["1"][0] == "omitted"
    assert second.cache["0"][1] == hydration.stamp(EPOCH)
    Reply.status_code = 403
    with pytest.raises(hydration.Halt, match="quota"):
        second.hydrate(["additional"])
    assert sizes == [50, 1, 1]
    second.close()


def test_unavailable_or_impossible_publications():
    item = {"status": {"privacyStatus": "unlisted"}, "snippet": {"publishedAt": "2026-01-01T00:00:00Z"}}
    assert hydration.classify(item, EPOCH)[0] == "not_public"
    item["status"]["privacyStatus"] = "public"
    assert hydration.classify(item, EPOCH)[0] == "invalid_time"
    assert hydration.classify(None, EPOCH)[0] == "omitted"


def test_maturity_and_cold_prior():
    rows = [post(i, i, views=float(i * i)) for i in range(7)]
    at = EPOCH + 10 * DAY
    priors = features.training_priors(rows, at)
    a = features.history_features(rows, at, priors, None)
    assert a["recent"] == [0, 1, 4]
    assert a["recent_average"] == pytest.approx(5 / 3)
    assert a["latest_feature_available_at"] == hydration.stamp(at)
    rows[-1].views = 1e8
    assert features.history_features(rows, at, priors, None) == a
    cold = features.history_features(rows[-2:], at, priors, None)
    assert cold["history_count"] == 0 and cold["recent_average"] == priors["gaming"]


def test_calendar_maturity_and_target_separation():
    groups = {f"C{i:03d}": [post(f"{i}-{d}", d) for d in range(140)] for i in range(40)}
    report, spans = features.calendar_runs(groups)
    schedule, width = features.chronological_schedule(groups, spans)
    assert len(report["per_day"]) == 140 and width == 14
    end = spans[0][1]
    events, names, splits, trends = features.build_events(groups, schedule, width, end)
    targets = [e["target_id"] for e in events if e["target_id"]]
    assert len(set(targets)) == len(targets)
    assert all(e["latest_feature_available_at"] <= e["decision_at"] for e in events)
    assert all(len(e["features"]) == len(names) for e in events)
    assert splits["calibration"]["latest_label"] <= splits["test"]["first"]
    assert trends[splits["test"]["first"]]["gaming"]["relative"] == 0
    assert features.chronological_schedule(groups, [(EPOCH, EPOCH + 30 * DAY)]) == ({}, None)
    prior = events[0]["features"]
    target = next(p for p in groups[events[0]["alias"]] if hydration.stamp(p.published) == events[0]["published_at"])
    target.views = 1e12
    target.topic = "travel"
    target.title = "changed target"
    assert features.build_events(groups, schedule, width, end)[0][0]["features"] == prior


def test_censoring_is_not_non_delivery():
    def status(posts, publishing=15, outcomes=30):
        return features.classify_delivery(posts, EPOCH, 14, EPOCH + publishing * DAY,
                                          EPOCH + outcomes * DAY)[0]

    assert status([]) == features.NO_POST
    assert status([], publishing=10) == "right_censored"
    assert status([post("a", 1)], outcomes=15) == "right_censored"
    assert status([post("b", 5, None)]) == "unavailable_outcome"
    assert status([post("c", 14)]) == features.OBSERVED


def test_readiness_blocks_incomplete_hydration(tmp_path, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    monkeypatch.setattr(data, "acquire", lambda *_: None)
    monkeypatch.setattr(data, "read_archive", lambda *_: ({"C001": [post(1, 0)]}, {"repeated_posts": 1}))
    events, ready, names = data.prepare(tmp_path, tmp_path / "public")
    assert events == names == []
    assert ready["status"] == "blocked_required" and ready["requests"] == 0
    assert json.loads((tmp_path / "public/data_readiness.json").read_text()) == ready


def test_preparation_resume_is_private_and_deterministic(tmp_path, monkeypatch):
    groups = {f"C{i:03d}": [post(f"private-{i}-{j}", j) for j in range(150)] for i in range(15)}
    monkeypatch.setattr(data, "acquire", lambda *_: None)
    monkeypatch.setattr(data, "read_archive", lambda *_: (groups, {"repeated_posts": 2250}))
    calls = []

    def lookup(ids, budget):
        budget.consume()
        calls.append(len(ids))
        return [{"id": key, "status": {"privacyStatus": "public"},
                 "snippet": {"publishedAt": hydration.stamp(EPOCH + DAY * int(key.split("-")[-1]))}}
                for key in ids], "x" * 64

    monkeypatch.setattr(hydration, "lookup", lookup)
    mounted = tmp_path / "input"
    destination = tmp_path / "output"
    events, ready, columns = data.prepare(mounted, mounted / "bundle")
    assert ready["status"] == "complete" and len(calls) == 45
    assert ready["leakage_audit"]["feature_time_violations"] == 0
    events2, ready2, columns2 = data.prepare(mounted, destination / "bundle", max_requests=0)
    assert events == events2 and columns == columns2 and ready2["requests"] == 0
    public = (destination / "bundle/data_readiness.json").read_text()
    assert "private-" not in public
    assert [p.name for p in (destination / "bundle").iterdir()] == ["data_readiness.json"]


def test_trend_shrinks_sparse_and_requires_calendar_support():
    at = EPOCH + 21 * DAY
    posts = [post(str(i), i, topic="music") for i in range(1, 22)]
    posts.extend(post(f"{i}-{j}", i) for i in range(1, 22) for j in range((i // 7) + 1))
    signals = features.topic_signals(posts, at)
    assert signals["gaming"]["relative"] > 0 > signals["music"]["relative"]
    assert signals["travel"]["relative"] is None
    assert features.topic_signals(posts, EPOCH + DAY)["gaming"]["relative"] is None
