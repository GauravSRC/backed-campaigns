"""Public link checks, submission allow-list and two explicit release commits."""
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import requests

from guard import git, guard
from release_bundle import ROOT, digest, require, scan
from release_report import REPO, STEM, summary
from release_video import FILM

MESSAGES = {"model": "release: import measured SMTPD forecasts and evaluation",
            "links": "release: publish verified submission links and report"}
PUSH = "git push origin HEAD:refs/heads/main"


def save(path, value):
    content = value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
    content = content.rstrip() + "\n"
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + ".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(temp, path)


def check_address(url):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.hostname and not parts.username and not parts.password
            and parts.port in (443, None) and len(url) <= 512 and
            not re.search(r"[\x00-\x20\\\"<>]|[?&](?:token|key|signature|access_token|password|x-amz-signature)=",
                          url, re.IGNORECASE), "Provide a permanent public HTTPS URL without credentials")
    host = parts.hostname.lower()
    require(all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(host, 443)),
            "Non-public address")
    return host


def verify_youtube_player(page, video_id):
    # YouTube also ships translated UI strings like "Video unavailable offline"
    # on playable pages. Inspect the anonymous player's actual status.
    player = re.search(r"\bytInitialPlayerResponse\s*=\s*(?=\{)", page)
    require(player is not None, "YouTube player metadata unavailable. Check signed-out access.")
    payload, _ = json.JSONDecoder().raw_decode(page, player.end())
    details = payload.get("videoDetails", {})
    require(payload.get("playabilityStatus", {}).get("status") == "OK"
            and details.get("isPrivate") is False, "YouTube video unavailable to signed-out viewers")
    require(video_id and details.get("videoId") == video_id, "YouTube video ID mismatch")
    require(details.get("lengthSeconds") == "120", "Expected a 120-second YouTube demo")


def check_link(url, *, movie=False):
    """Anonymous GET, no cookies. Reject private redirects and sign-in interstitials."""
    original = urlsplit(url)
    for _ in range(6):
        host = check_address(url)
        require(host not in {"accounts.google.com", "login.microsoftonline.com", "vercel.com"},
                "Link requires authentication")
        with requests.get(url, timeout=(8, 20), allow_redirects=False, stream=True) as response:
            if response.is_redirect:
                url = urljoin(url, response.headers["Location"])
                continue
            require(response.status_code in (200, 206), f"Public link returned HTTP {response.status_code}")
            mime = response.headers.get("Content-Type", "").lower()
            if movie and not mime.startswith("video/"):
                require("html" in mime, "Use a public video page or a direct video URL")
                youtube = host in {"youtube.com", "www.youtube.com", "m.youtube.com"} and urlsplit(url).path == "/watch"
                limit = 3_145_728 if youtube else 1_048_576
                data = bytearray()
                for chunk in response.iter_content(16384):
                    data.extend(chunk)
                    if len(data) >= limit:
                        break
                page = data.decode("utf-8", errors="replace")
                if youtube:
                    video_id = (original.path.strip("/") if original.hostname == "youtu.be"
                                else parse_qs(original.query).get("v", [None])[0])
                    verify_youtube_player(page, video_id)
                    return
                page = page.lower()
                require(not any(t in page for t in ("this video is private", "video unavailable",
                            "you need access", "request access to this file", "this video has been removed"))
                        and any(t in page for t in ("og:video", "video/mp4", "<video", "videoplayer",
                                                   "videoobject", ".mp4", "ytinitialplayerresponse")),
                        "No public video detected. Verify logged-out access or use a direct MP4 URL.")
            return
    raise ValueError("Too many redirects")


def check_branch():
    require(git("branch", "--show-current") == "main" and
            git("remote", "get-url", "--push", "origin").removesuffix(".git") in
            (REPO, "git@github.com:GauravSRC/backed-campaigns"), "Unexpected branch or push destination")
    require(not git("diff", "--cached", "--name-only"), "Unrelated files staged. Preserve them before releasing.")


def remote_model():
    check_branch()
    try:
        git("fetch", "--quiet", "origin", "main")
        require(git("rev-parse", "FETCH_HEAD:artifacts/production") ==
                git("rev-parse", "HEAD:artifacts/production") and
                not git("status", "--porcelain", "--", "artifacts/production"),
                "Different or unpublished production model")
    except (subprocess.CalledProcessError, ValueError):
        raise ValueError("Verify the model commit on GitHub before deployment. Run " + PUSH) from None


def committed(phase):
    return MESSAGES[phase] in git("log", "--format=%s", "HEAD").splitlines()


def release_commit(phase, push):
    check_branch()
    paths = ["release_status.json"]
    if phase == "model":
        paths += ["artifacts/production", "README.md", "docs/JUDGE_QA.md"]
    else:
        paths += ["README.md", "scripts/release_publish.py", "tests/test_release.py"]
        paths += [f"submission/{name}" for name in (STEM + ".pdf", FILM + ".txt", FILM + ".srt",
                   "README_SUBMISSION.txt", "links.json", "evidence.md", "completion.json", "reproduction.md")]
    if git("status", "--porcelain", "--", *paths):
        require(not committed(phase), f"The {phase} release commit already exists. No extra commit created.")
        guard(2 if phase == "model" else 1)
        git("add", "--", *paths)
        if git("diff", "--cached", "--name-only"):
            subprocess.run(["git", "commit", "-m", MESSAGES[phase], "--", *paths], cwd=ROOT, check=True)
    if push:
        try:
            subprocess.run(PUSH.split(), cwd=ROOT, check=True)
            require(git("ls-remote", "origin", "refs/heads/main").split()[0] == git("rev-parse", "HEAD"),
                    "Remote HEAD differs")
        except (subprocess.CalledProcessError, ValueError, IndexError):
            raise ValueError("Push unverified. Run " + PUSH) from None
    else:
        print("Before deployment or submission, run", PUSH)


def measured_docs(manifest, metrics):
    start = "<!-- results:start -->"
    end = "<!-- results:end -->"
    paths = (ROOT / "README.md", ROOT / "docs/JUDGE_QA.md")
    updates = {}
    for path in paths:
        old = path.read_text(encoding="utf8")
        require(old.count(start) == old.count(end) == 1 and old.index(start) < old.index(end),
                f"Missing results section in {path.name}")
        updates[path] = old.split(start)[0] + start + "\n\n" + summary(manifest, metrics) + "\n\n" + end + old.split(end)[1]
    for path, content in updates.items():
        save(path, content)


def package(dest, pdf, manifest, metrics, fixture, site, video, ready, duration, include_movie):
    director = dest / "README_SUBMISSION.txt"
    evidence = dest / "evidence.md"
    movie = dest / (FILM + ".mp4")
    title = "Backed   /   Spend It Right   /   EnCode 2027   /   outlier   /   Gaurav Singh (solo)"
    state = "DRAFT   /   Development fixture. No measured research results." if fixture else (
        "Verified release" if ready else "Review copy   /   Public video link or verification pending.")
    notes = (f"{title}\n{state}\n\nRepository   {REPO}\nApplication   {site or 'Pending'}\n"
             f"Evidence   {site + '/evidence' if site else 'Pending'}\n"
             f"Demo video   {video or movie.name}\n\n"
             "Use Node 22, npm ci, npm run build, then npm run start. See docs/ADAPTIVE_CALENDAR_PROTOCOL.md for the offline experiment.\n"
             "Try a sunscreen launch for college students with ₹10 lakh. Inspect evidence, force another creator into the mix, "
             "cut spend to ₹6 lakh and approve that version. Use fictitious briefs only.\n")
    save(director, notes)
    body = state if fixture else summary(manifest, metrics) + (
        f'\n\nConfig SHA-256 \x60{manifest["config_hash"]}\x60. See artifacts/production/manifest.json '
        'for source checksums, event support, model settings and limitations.')
    scan(body, "submission evidence")
    save(evidence, body)
    save(dest / "links.json", {"repository": REPO, "application": site, "video": video,
                               "evidence": site + "/evidence" if site else None})
    files = [director, pdf, evidence, dest / "links.json"]
    if not fixture:
        protocol = (ROOT / "docs/ADAPTIVE_CALENDAR_PROTOCOL.md").read_text(encoding="utf8")
        protocol = protocol.replace("](../", "](" + REPO + "/blob/main/").replace(
            "](DATA.md)", "](" + REPO + "/blob/main/docs/DATA.md)")
        save(dest / "reproduction.md", protocol)
        files += [dest / "reproduction.md", dest / (FILM + ".srt")]
    if include_movie or not video:
        files.append(movie)
    target = dest / (STEM + ".zip")
    temp = target.with_suffix(".tmp.zip")
    with zipfile.ZipFile(temp, "w") as archive:
        for path in files:
            info = zipfile.ZipInfo(path.name, (2026, 12, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if path.suffix == ".mp4" else zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(temp) as archive:
        require(set(archive.namelist()) == {path.name for path in files} and not archive.testzip(),
                "Submission archive differs from allow-list")
    temp.replace(target)
    save(dest / "completion.json", {
        "submission_zip_ready": ready, "development_fixture": fixture,
        "zip_bytes": target.stat().st_size, "zip_sha256": digest(target),
        "pdf_pages": 5, "duration_seconds": duration, "mp4_sha256": digest(movie),
        "model_version": manifest["model_version"], "video_url_verified": bool(ready and video),
        "contents": {path.name: digest(path) for path in files}})
    print(f"{state}\n{target} ({target.stat().st_size:,} bytes)\n{movie}\n{pdf}")
