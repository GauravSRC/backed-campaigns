"""Resumable private event-date hydration. One active request, no credential in URLs."""
from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

ENDPOINT = "https://youtube.googleapis.com/youtube/v3/videos"
MIN_DATE = datetime(2005, 2, 14, tzinfo=UTC)
# Version 1 was already public in March 2025. Later timestamps cannot describe it.
MAX_DATE = datetime(2025, 3, 7, tzinfo=UTC)


def stamp(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


class Halt(RuntimeError):
    """Safe interruption; all completed batches remain usable on resume."""


@dataclass
class Budget:
    limit: int
    deadline: float | None
    attempts: int = 0
    retries: int = 0

    def consume(self):
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise Halt("Preparation time budget reached. Resume with the private checkpoint.")
        if self.attempts >= self.limit:
            raise Halt("Preparation request budget reached. Check free quota before resuming.")
        self.attempts += 1


def lookup(ids: list[str], budget: Budget) -> tuple[list, str]:
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        raise Halt("YOUTUBE_API_KEY is required to retrieve actual publication times.")
    params = dict(part="snippet,status", fields="items(id,snippet(publishedAt),status(privacyStatus))",
                  id=",".join(ids))
    for attempt in range(3):
        if attempt:
            time.sleep(2 ** (attempt - 1))
        budget.consume()
        budget.retries += int(attempt > 0)
        try:
            response = requests.get(ENDPOINT, headers={"X-Goog-Api-Key": key}, params=params,
                                    timeout=(10, 30), allow_redirects=False)
            code = response.status_code
            if code == 200:
                items = response.json()["items"]
                if not isinstance(items, list) or any(x["id"] not in ids for x in items):
                    raise ValueError
                return items, hashlib.sha256(response.content).hexdigest()
            if code in (403, 429):
                raise Halt(f"YouTube HTTP {code}. Check quota, key restrictions and API access before resuming.")
            if code < 500 and code != 408:
                raise Halt(f"YouTube HTTP {code}. Check API configuration.")
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass
    raise Halt("Unable to retrieve a valid batch after three attempts. Resume from the checkpoint.")


def classify(item: dict | None, now: datetime) -> tuple[str, str | None]:
    if item is None:
        return "omitted", None
    try:
        if item["status"]["privacyStatus"] != "public":
            return "not_public", None
        dt = datetime.fromisoformat(item["snippet"]["publishedAt"])
        if dt.tzinfo is None or not MIN_DATE <= dt < min(now, MAX_DATE):
            return "invalid_time", None
        return "public", stamp(dt)
    except (TypeError, KeyError, ValueError):
        return "invalid_metadata", None


class Hydrator:
    def __init__(self, path: Path, budget: Budget):
        self.budget = budget
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS dates (
            video TEXT PRIMARY KEY, state TEXT, published TEXT, retrieved TEXT,
            response_sha256 TEXT, http_status INTEGER)""")
        stale = stamp(datetime.now(UTC) - timedelta(days=29))
        self.previous = dict(self.db.execute("SELECT video,state FROM dates WHERE retrieved<?", (stale,)))
        self.db.execute("DELETE FROM dates WHERE retrieved<?", (stale,))
        self.db.commit()
        self.cache = {v: (state, dt, when) for v, state, dt, when in self.db.execute(
            "SELECT video,state,published,retrieved FROM dates")}
        self.changes = 0

    def hydrate(self, requested: list[str]) -> None:
        missing = [v for v in requested if v not in self.cache]
        for start in range(0, len(missing), 50):
            ids = missing[start:start + 50]
            items, checksum = lookup(ids, self.budget)
            by_id = {row["id"]: row for row in items}
            now = datetime.now(UTC)
            with self.db:
                for video in ids:
                    state, dt = classify(by_id.get(video), now)
                    self.changes += self.previous.get(video, state) != state
                    self.cache[video] = state, dt, stamp(now)
                    self.db.execute("INSERT INTO dates VALUES (?,?,?,?,?,200)",
                                    (video, state, dt, stamp(now), checksum))

    def close(self):
        self.db.close()
