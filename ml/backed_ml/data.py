"""Orchestrate checksum-pinned ingestion, resumable date lookup and temporal support gates."""
from __future__ import annotations

import json
import shutil
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from .archive import SHA256, TOPICS, acquire, read_archive
from .features import build_events, calendar_runs, chronological_schedule
from .hydration import Budget, Halt, Hydrator
from .text import ENCODER, encode_titles


def restore(root: Path, private: Path):
    """Only restore known checkpoint types from a previous private Kaggle output."""
    private.mkdir(parents=True, exist_ok=True)
    vectors = private / "embeddings"
    vectors.mkdir(exist_ok=True)
    for mounted in sorted(root.rglob("backed_private")):
        if mounted.resolve() == private.resolve():
            continue
        checkpoint = mounted / "hydration.sqlite"
        if checkpoint.is_file() and not (private / checkpoint.name).exists():
            shutil.copyfile(checkpoint, private / checkpoint.name)
        for file in (mounted / "embeddings").glob("*.npy"):
            if not (vectors / file.name).exists():
                shutil.copyfile(file, vectors / file.name)


def availability(cohort, records):
    public = {}
    requested = [p for posts in cohort.values() for p in posts]
    statuses = Counter()
    retrieved = []
    for alias, posts in cohort.items():
        kept = []
        for post in posts:
            state, published, when = records.get(post.video, ("pending", None, None))
            statuses[state] += 1
            if when is not None:
                retrieved.append(when)
            if state == "public":
                post.published = datetime.fromisoformat(published)
                kept.append(post)
        if kept:
            public[alias] = sorted(kept, key=lambda post: (post.published, post.video))
    info = {
        "status_counts": dict(statuses), "retrieval_first": min(retrieved, default=None),
        "retrieval_last": max(retrieved, default=None),
        "topics_before": dict(Counter(post.topic for post in requested)),
        "topics_after": dict(Counter(p.topic for posts in public.values() for p in posts)),
        "histories_before": dict(Counter(str(len(posts)) for posts in cohort.values())),
        "histories_after": dict(Counter(str(len(public.get(k, []))) for k in cohort)),
        "missing_subscriber_rank": sum(p.subscribers is None for posts in public.values() for p in posts),
    }
    return public, info


def prepare(data_root: Path, output_root: Path, max_requests: int = 2100, seed: int = 2027,
            deadline: float | None = None, mode: str = "metadata") -> tuple[list[dict], dict, list[str]]:
    if mode not in ("metadata", "text_fusion") or max_requests < 0:
        raise ValueError("Unknown preparation mode or negative request budget")
    root, output = Path(data_root), Path(output_root)
    output.mkdir(parents=True, exist_ok=True)
    private = output.parent / "backed_private"
    restore(root, private)
    budget = Budget(max_requests, deadline)
    ready = {
        "status": "incomplete", "source_sha256": SHA256, "mode": mode, "seed": seed,
        "encoder": ENCODER if mode == "text_fusion" else None, "target_days": 7, "lag_days": 1,
        "target": "SMTPD Day 7 cumulative views, daily observation with one additional day of lag",
        "topic_mapping": TOPICS, "window_days": None, "calendar": {}, "counts": {}, "splits": {},
        "expansion": [], "max_requests": max_requests,
        "selection": "Retrospective archived URL groups with at least five posts. Current public status required.",
        "hydration_source": "YouTube videos.list snippet.publishedAt and status.privacyStatus, retrieved later",
        "rank_policy": "Median archived subscriber rank across retained rows. Snapshot timing unknown. Min sensitivity.",
    }

    def persist(status, reason=None):
        ready.update(status=status, reason=reason, requests=budget.attempts, retries=budget.retries)
        temporary = output / "readiness.tmp"
        temporary.write_text(json.dumps(ready, indent=2, allow_nan=False), encoding="utf-8")
        temporary.replace(output / "data_readiness.json")

    try:
        groups, counts = read_archive(acquire(root, private), seed)
        ready["counts"] = counts
        records = Hydrator(private / "hydration.sqlite", budget)
        try:
            sequence = iter(groups.items())
            cohort, ids = {}, []
            for limit in (30000, 60000, counts["repeated_posts"]):
                if len(ids) >= counts["repeated_posts"]:
                    break
                while len(ids) < min(limit, counts["repeated_posts"]):
                    alias, posts = next(sequence)
                    cohort[alias] = posts
                    ids.extend(p.video for p in posts)
                try:
                    records.hydrate(ids)
                finally:
                    public, summary = availability(cohort, records.cache)
                    counts.update(cohort=len(ids), public=sum(map(len, public.values())),
                                  cohort_creators=len(cohort), public_creators=len(public))
                    calendar, spans = calendar_runs(public)
                    ready.update(availability=summary, calendar=calendar, changed_status=records.changes)
                schedule, window = chronological_schedule(public, spans)
                ready["expansion"].append({"posts": len(ids), "public": counts["public"], "window": window})
                if schedule:
                    ready["window_days"] = window
                    break
        finally:
            records.close()
        if not ready["window_days"]:
            raise Halt("Insufficient continuous calendar support for four mature chronological partitions.")
        persist("incomplete")
        if deadline is not None and time.monotonic() >= deadline:
            raise Halt("Preparation time budget reached. Resume with the private checkpoint.")
        vectors = None
        if mode == "text_fusion":
            vectors = encode_titles([p for posts in public.values() for p in posts],
                                    private / "embeddings", deadline)
        selected_span = next((start, end) for start, end in spans if start <= schedule["train"][0] < end)
        ready["calendar"]["selected_first"] = selected_span[0].isoformat()
        ready["calendar"]["selected_end_exclusive"] = selected_span[1].isoformat()
        events, names, splits, trends = build_events(public, schedule, window, selected_span[1], vectors)
        ready.update(splits=splits, trends=trends,
                     leakage_audit={"feature_time_violations": sum(
                         row["latest_feature_available_at"] > row["decision_at"] for row in events),
                         "unique_targets": len({e["target_id"] for e in events if e["target_id"]}),
                         "embargo_days": 8, "frozen_priors_at": splits["train"]["first"]})
        persist("complete")
        return events, ready, names
    except Halt as exc:
        persist("blocked_required", str(exc))
    except (RuntimeError, ValueError, OSError) as exc:
        persist("failed", f"Preparation failed ({type(exc).__name__}). Check mounted CSV and private cache.")
        raise
    return [], ready, []
