"""Private SMTPD ingestion. Only aggregate counts and anonymous features leave this layer."""
from __future__ import annotations

import csv
import hashlib
import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

import numpy as np

URL = "https://huggingface.co/datasets/zw773577332/SMTPD/resolve/main/basic_view_pn.csv"
SHA256 = "1c7647f513d69c5926319bc690004b5efabd6f058938c741a81c979cd84a1ed5"
HEADER = ("video_id video_url video_cover user_url user_image user_id category title tags "
          "description user_subscribers video_duration title_length tag_num desc_length").split()
HEADER += [f"Day {i}" for i in range(1, 31)]
TOPICS = {
    "Howto Style": "lifestyle", "People Blogs": "lifestyle", "Education": "education",
    "Sports": "sports", "Gaming": "gaming", "Entertainment": "entertainment",
    "Film Animation": "entertainment", "Comedy": "entertainment", "Music": "music",
    "Science Technology": "technology", "News Politics": "news", "Travel Events": "travel",
    "Pets Animals": "animals", "Autos Vehicles": "automotive", "Nonprofits Activism": "other",
}


@dataclass(slots=True)
class Post:
    video: str
    topic: str
    title: str
    subscribers: float | None
    views: float | None
    published: datetime | None = None


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify(path: Path) -> None:
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != SHA256:
            raise ValueError("SMTPD SHA-256 mismatch. Mount the exact basic_view_pn.csv.")


def acquire(root: Path, cache: Path) -> Path:
    """Prefer a mounted Kaggle input, otherwise download to private writable storage."""
    for folder in (root, cache):
        path = next(folder.rglob("basic_view_pn.csv"), None)
        if path is not None:
            verify(path)
            return path
    tmp = cache / "smtp.part"
    try:
        with urlopen(URL, timeout=90) as src, tmp.open("wb") as dst:
            while block := src.read(2 ** 20):
                dst.write(block)
        verify(tmp)
    except Exception:
        raise RuntimeError("SMTPD download failed validation. Mount basic_view_pn.csv privately.") from None
    return tmp.replace(cache / "basic_view_pn.csv")


def normalized_group(url: str) -> str | None:
    # URL paths can be case sensitive. Never combine placeholders into one creator.
    parsed = urlsplit(url.strip())
    path = parsed.path.rstrip("/")
    if parsed.hostname not in ("www.youtube.com", "youtube.com", "m.youtube.com") or not path:
        return None
    return "youtube.com" + path


def sanitize(title: str, name: str) -> str:
    title, name = (unicodedata.normalize("NFKC", s).casefold() for s in (title, name))
    title = re.sub(r"\S*@\S+|(?:https?://|www\.|youtu\.be/)\S+|\bUC[\w-]{22}\b", " ", title, flags=re.I)
    if name.strip():
        title = title.replace(name.strip(), " ")
    return " ".join(title.split())[:256]


def counts_from_scores(scores: np.ndarray) -> np.ndarray:
    with np.errstate(over="ignore", invalid="ignore"):
        views = (np.exp2(np.asarray(scores, dtype=np.float64)) - 1) * np.arange(1, 31)
    if not np.isfinite(views).all() or (views < 0).any() or (np.diff(views, axis=-1) < -1.5).any():
        raise ValueError("Invalid SMTPD cumulative trajectory")
    return views


def read_archive(path: Path, seed: int) -> tuple[dict[str, list[Post]], dict]:
    """Caller verifies the production checksum using acquire. Never emit raw rows."""
    csv.field_size_limit(16 * 1024 * 1024)
    seen: dict[str, str] = {}
    conflicts: set[str] = set()
    unique: dict[str, tuple[str, Post]] = {}
    raw = 0
    min_step = math.inf
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src)
        if next(reader, None) != HEADER:
            raise ValueError("SMTPD header mismatch")
        from itertools import islice
        while batch := list(islice(reader, 4096)):
            if any(len(row) != len(HEADER) or not re.fullmatch(r"[\w-]{11}", row[0]) for row in batch):
                raise ValueError("Invalid SMTPD row or video ID")
            values = counts_from_scores([row[15:] for row in batch])
            min_step = min(min_step, float(np.diff(values, axis=1).min()))
            raw += len(batch)
            for row, views in zip(batch, values[:, 6]):
                video = row[0]
                fingerprint = digest(repr(row))
                if video in seen:
                    if seen[video] != fingerprint:
                        conflicts.add(video)
                        unique.pop(video, None)
                    continue
                seen[video] = fingerprint
                category = " ".join(row[6].replace("&", " ").split())
                subs = float(row[10] or "nan")
                post = Post(video, TOPICS.get(category, "other"), sanitize(row[7], row[5]),
                            subs if np.isfinite(subs) else None, float(views))
                unique[video] = (row[3], post)
    archived = Counter(url for url, _ in unique.values())
    grouped = defaultdict(list)
    for url, post in unique.values():
        if group := normalized_group(url):
            grouped[group].append(post)
    order = sorted((key for key, group in grouped.items() if len(group) >= 5),
                   key=lambda key: digest(f"backed:{seed}:{key}"))
    # A fixed seeded permutation establishes both aliases and monotone cohort prefixes.
    cohort = {f"C{i:03d}": sorted(grouped[key], key=lambda p: p.video)
              for i, key in enumerate(order, start=1)}
    counts = {
        "raw_rows": raw, "distinct_ids": len(seen), "conflicts": len(conflicts),
        "clean_rows": len(unique), "archived_groups": len(archived),
        "archived_repeated_groups": sum(n >= 5 for n in archived.values()),
        "archived_repeated_posts": sum(n for n in archived.values() if n >= 5),
        "invalid_group_posts": len(unique) - sum(map(len, grouped.values())),
        "creators": len(grouped), "repeated_creators": len(cohort),
        "repeated_posts": sum(map(len, cohort.values())), "largest_decrease": max(-min_step, 0.0),
        "missing_subscriber_rank": sum(p.subscribers is None for posts in cohort.values() for p in posts),
        "varying_subscriber_rank": sum(len({p.subscribers for p in posts}) > 1 for posts in cohort.values()),
    }
    return cohort, counts
