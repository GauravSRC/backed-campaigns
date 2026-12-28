"""One decision-time definition for training, calibration, testing and replay."""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from statistics import mean, median

import numpy as np

from .archive import TOPICS, Post, digest
from .hydration import stamp

DAY = timedelta(days=1)
MATURITY = 8 * DAY
PARTITIONS = ("train", "tune", "calibration", "test")
OBSERVED = "observed_post_with_outcome"
NO_POST = "no_observed_post_with_complete_window"
TOPIC_KEYS = sorted(set(TOPICS.values()))
BASE_FEATURES = [
    "log_mean3", "log_mean5", "log_mean10", "median_log", "p10_log", "p90_log",
    "std_log", "iqr_log", "count", "history_days", "known_rate_week", "days_since_post",
    "change3_vs_10", "log_shrunk_mean", "log_prior", "no_mature_history", "few_mature_posts",
    "mean_title_length", "missing_titles", "repeated_fraction",
] + [f"share_{topic}" for topic in TOPIC_KEYS]


def calendar_runs(groups: dict[str, list[Post]]) -> tuple[dict, list[tuple[datetime, datetime]]]:
    days = Counter(p.published.date().isoformat() for rows in groups.values() for p in rows)
    if not days:
        return {}, []
    spans = []
    for day in sorted(days):
        date = datetime.fromisoformat(day).replace(tzinfo=UTC)
        if not spans or spans[-1][1] != date:
            spans.append([date, date + DAY])
        else:
            spans[-1][1] += DAY
    # Later-retrieved timestamps can include isolated earlier or later observations.
    # Never extend delivery support across calendar gaps.
    spans.sort(key=lambda span: span[0] - span[1])
    start, end = spans[0]
    return {"first": min(days), "last": max(days), "per_day": dict(sorted(days.items())),
            "continuous_first": stamp(start), "continuous_end_exclusive": stamp(end)}, spans


def chronological_schedule(groups: dict[str, list[Post]], spans: list) -> tuple[dict, int | None]:
    """Freeze the longest supported window using publication density, never measured errors."""
    dates = [[p.published for p in posts] for posts in groups.values()]
    for window in (14, 7, 3, 1):
        width = window * DAY
        for start, end in spans:
            # Every SMTPD post has a 30-day trajectory. A full publishing window
            # ends strictly before end. Last archived Day 30 suffices for outcome follow-up.
            first = start + MATURITY + DAY
            n = (end - first - 3 * MATURITY - timedelta(microseconds=1)) // width
            if n < 4:
                continue
            # Keep the latest available decision and cap computational cost.
            first += (end - first - 3 * MATURITY - timedelta(microseconds=1)) % width
            side = max(1, round(n * .15))
            schedule = {}
            cursor = first
            for part, count, cap in zip(PARTITIONS, (n - 3 * side, side, side, side), (18, 5, 5, 5)):
                indices = np.linspace(0, count - 1, min(count, cap), dtype=int)
                schedule[part] = [cursor + int(i) * width for i in indices]
                cursor += count * width + MATURITY
            supported = True
            for part, floor in zip(PARTITIONS, (40, 8, 12, 10)):
                counts = []
                for cutoff in schedule[part]:
                    # Only count pairs with prior mature support and a later timestamp.
                    counts.append(sum(seq[0] + MATURITY <= cutoff and
                                      bisect_right(seq, cutoff + width) > bisect_right(seq, cutoff)
                                      for seq in dates))
                if not min(counts) or sum(counts) < floor:
                    supported = False
                    break
            if supported:
                return schedule, window
    return {}, None


def classify_delivery(posts: list[Post], decision: datetime, window: int,
                      publication_end: datetime, followup_end: datetime):
    end = decision + window * DAY
    if end >= publication_end or end + MATURITY > followup_end:
        return "right_censored", None
    post = next((p for p in posts if decision < p.published <= end), None)
    if not post:
        return NO_POST, None
    return (OBSERVED if post.views is not None else "unavailable_outcome"), post


def topic_signals(posts: list[Post], at: datetime) -> dict:
    """Damped 7-day share forecast, shrunk towards persistence with thin support."""
    weeks = [Counter() for _ in range(3)]
    active_days = [set() for _ in weeks]
    mature = defaultdict(list)
    for p in posts:
        age = at - p.published
        if timedelta(0) <= age < 21 * DAY:
            i = age // (7 * DAY)
            weeks[i][p.topic] += 1
            active_days[i].add(p.published.date())
        if MATURITY <= age < 21 * DAY + MATURITY and p.views is not None:
            mature[p.topic].append(p.views)
    signals = {}
    for topic in TOPIC_KEYS:
        count = sum(w[topic] for w in weeks)
        a, b, c = [w[topic] / max(1, w.total()) for w in weeks]
        forecast = growth = None
        if count >= 20 and min(map(len, active_days)) >= 6 and a > 0:
            slope = .65 * (a - b) + .35 * (b - c)
            forecast = min(1., max(0., a + .5 * slope * count / (count + 40)))
            growth = forecast / a - 1
        signals[topic] = {
            "support": count, "flat_share": a, "forecast_share_7d": forecast, "relative": growth,
            "mature_mean": mean(mature[topic]) if mature[topic] else None,
            "mature_n": len(mature[topic]),
        }
    return signals


def training_priors(posts: list[Post], first_cutoff: datetime) -> dict[str, float]:
    by_topic = defaultdict(list)
    for post in posts:
        if post.published + MATURITY <= first_cutoff and post.views is not None:
            by_topic[post.topic].append(post.views)
    global_mean = mean(v for values in by_topic.values() for v in values)
    return {topic: (sum(by_topic[topic]) + 10 * global_mean) / (10 + len(by_topic[topic]))
            for topic in TOPIC_KEYS}


def history_features(past: list[Post], at: datetime, priors: dict, embeddings: dict | None):
    mature = [p for p in past if p.published + MATURITY <= at and p.views is not None]
    n = len(mature)
    recent = [p.views for p in mature[-10:]]
    mix = Counter(p.topic for p in past)
    topic = min(mix, key=lambda k: (-mix[k], k))
    prior = priors[topic]
    average = mean(recent[-5:]) if n else prior
    means = [float(np.log1p(mean(recent[-k:]))) if n else None for k in (3, 5, 10)]
    spread = [None] * 5
    if n:
        values = np.log1p(recent)
        q10, q25, q50, q75, q90 = np.quantile(values, [.1, .25, .5, .75, .9])
        spread = [q50, q10, q90, np.std(values), q75 - q25]
    duration = (at - past[0].published) / DAY
    last = (at - past[-1].published) / DAY
    titles = [p.title for p in past[-10:] if p.title]
    repetition = 1 - len(set(titles)) / len(titles) if titles else 0.
    shrunk = (sum(recent) + 3 * prior) / (len(recent) + 3)
    features = means + spread + [
        n, duration, len(past) * 7 / max(duration, 7), last, means[0] - means[2] if n else None,
        np.log1p(shrunk), np.log1p(prior), n == 0, n < 3,
        mean(map(len, titles)) if titles else None, 1 - len(titles) / min(10, len(past)), repetition,
    ] + [mix[t] / len(past) for t in TOPIC_KEYS]
    if embeddings is not None:
        vectors = np.stack([embeddings[p.video] for p in past[-10:]])
        features += [np.std(vectors, axis=0).mean(), *vectors.mean(axis=0)]
    latest = max(past[-1].published, mature[-1].published + MATURITY if n else past[-1].published)
    assert latest <= at
    return {
        "history_count": n, "topic": topic, "recent": recent, "recent_average": average,
        "repeated_fraction": repetition, "latest_feature_available_at": stamp(latest),
        "features": [float(x) if x is not None else None for x in features],
    }


def build_events(groups: dict[str, list[Post]], schedule: dict, window: int,
                 publication_end: datetime, embeddings: dict | None = None):
    all_posts = [p for posts in groups.values() for p in posts]
    initial = schedule["train"][0]
    priors = training_priors(all_posts, initial)
    names = BASE_FEATURES.copy()
    if embeddings is not None:
        names += ["embedding_dispersion"] + [f"embedding_{i}" for i in range(384)]
    events, trends, splits, target_ids = [], {}, {}, set()
    ranks = {}
    for alias, posts in groups.items():
        values = [p.subscribers for p in posts if p.subscribers is not None]
        ranks[alias] = (median(values), min(values)) if values else (None, None)
    previous_label = ""
    for part in PARTITIONS:
        start = len(events)
        cutoffs = schedule[part]
        assert previous_label <= stamp(cutoffs[0])
        for at in cutoffs:
            trends[stamp(at)] = topic_signals(all_posts, at)
            for alias, posts in groups.items():
                past = [p for p in posts if p.published <= at]
                if not past:
                    continue
                history = history_features(past, at, priors, embeddings)
                # The globally shrunk prior is fixed at the first training decision.
                history["latest_feature_available_at"] = max(
                    history["latest_feature_available_at"], stamp(initial)
                )
                signal = trends[stamp(at)][history["topic"]]
                status, target = classify_delivery(posts, at, window, publication_end,
                                                   publication_end + 29 * DAY)
                if target:
                    assert target.video not in target_ids
                    target_ids.add(target.video)
                events.append({
                    **history, "alias": alias, "decision_at": stamp(at),
                    "event_id": digest(alias + stamp(at))[:20], "partition": part,
                    "target_id": digest("target:" + target.video)[:20] if target else None,
                    "views": target.views if target else None, "status": status,
                    "published_at": stamp(target.published) if target else None,
                    "label_available_at": stamp(target.published + MATURITY) if target else None,
                    "subscriber_rank": ranks[alias][0], "subscriber_rank_low": ranks[alias][1],
                    "trend": signal["relative"], "trend_support": signal["support"],
                })
        selected = events[start:]
        observed = [e for e in selected if e["status"] == OBSERVED]
        previous_label = max(e["label_available_at"] for e in observed)
        splits[part] = {
            "first": stamp(cutoffs[0]), "last": stamp(cutoffs[-1]), "cutoffs": list(map(stamp, cutoffs)),
            "events": len(selected), "observed": len(observed), "latest_label": previous_label,
            "creators": len({e["alias"] for e in selected}),
            "status_counts": dict(Counter(e["status"] for e in selected)),
            "cold_start_observed": sum(e["history_count"] == 0 for e in observed),
        }
    return events, names, splits, trends
