"""Import, prove, record and package. See docs/RELEASE.md for the two commit boundaries."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

# A direct invocation on a fresh checkout uses the same pinned launcher.
# Check before importing any release dependencies.
if __name__ == "__main__" and Path(sys.prefix).resolve() != Path(__file__).resolve().parents[1] / ".venv":
    from launch import main as launch_release
    raise SystemExit(launch_release())

import requests

from guard import git, guard
from release_bundle import ROOT, digest, installing, parse, read, require, scan, unpack, validate
from release_publish import (REPO, PUSH, check_branch, check_link, committed, measured_docs,
                             package, release_commit, remote_model, save)
from release_report import font_files, report
from release_video import FILM, encode, media_tools, probe

PRODUCTION = ROOT / "artifacts/production"
DEVELOPMENT = ROOT / "artifacts/development"
WORK = ROOT / "private/release"
DEST = ROOT / "submission"
STATUS = ROOT / "release_status.json"


def run(*args, capture=False, **kwargs):
    command = list(map(str, args))
    result = subprocess.run(command, check=False, cwd=ROOT, text=True,
                            stdout=subprocess.PIPE if capture else None, **kwargs)
    if capture and result.stdout:
        print(result.stdout.strip())
    result.check_returncode()
    return result.stdout


def npm(script, *args, capture=False):
    print(f"\nRunning {script}", flush=True)
    command = ["npm", "run", script]
    if os.name == "nt":
        # Bypass cmd.exe when forwarding paths and URLs to npm.
        cli = Path(shutil.which("node")).parent / "node_modules/npm/bin/npm-cli.js"
        require(cli.is_file(), "Install Node 22 with the bundled npm CLI")
        command = ["node", cli, "run", script]
    if args:
        command.extend(["--", *args])
    text = run(*command, capture=capture)
    if capture:
        return parse(text.strip().splitlines()[-1])


def preflight():
    require(Path(sys.prefix).resolve() == (ROOT / ".venv").resolve(),
            "Use python scripts/launch.py to activate the project environment")
    node = run("node", "--version", capture=True).strip()
    require(node.startswith("v22."), "Use Node 22.x")
    print("INR fonts", *font_files())
    print("Media tools", *media_tools())
    run("node", "-e", "require('playwright').chromium.launch({headless:true}).then(b=>b.close())")
    print("Chromium and PDF renderer available")


@contextlib.contextmanager
def local_site():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(["node", "node_modules/next/dist/bin/next", "start",
                                "-H", "127.0.0.1", "-p", str(port)], cwd=ROOT)
    try:
        for _ in range(90):
            require(process.poll() is None, "Next.js stopped during startup")
            try:
                if requests.get(url + "/api/health", timeout=2).ok:
                    break
            except requests.RequestException:
                pass
            time.sleep(.5)
        else:
            raise ValueError("Local health check timed out")
        yield url
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def fingerprint(bundle):
    h = hashlib.sha256()
    for base in ("app", "components", "lib", "public", "scripts/capture.ts",
                 "scripts/release_video.py", "package-lock.json"):
        path = ROOT / base
        for item in sorted(path.rglob("*") if path.is_dir() else [path]):
            if item.is_file():
                h.update(item.relative_to(ROOT).as_posix().encode())
                h.update(item.read_bytes().replace(b"\r\n", b"\n"))
    h.update((bundle / "manifest.json").read_bytes())
    return h.hexdigest()


def build(bundle, work):
    npm("verify")
    npm("build")
    npm("e2e")
    npm("bench", bundle, work / "bench.json")
    save(work / "built.json", {"fingerprint": fingerprint(bundle)})


def mark(fixture, deployed=False, live=False, recorded=False, ready=False):
    pending = []
    if fixture:
        pending += ["Inspect quota and run the pinned Kaggle notebook with YouTube and Gemini secrets.",
                    "Download backed_artifacts.zip and run the model phase with --commit --push."]
    if fixture or not deployed:
        pending += ["Deploy the trained commit on Vercel. Run assets with --site-url."]
    if not live:
        pending += ["Verify a successful live Gemini interpretation with a fictitious public brief."]
    if not ready:
        pending += ["Upload the generated real demo. Run links with both public URLs and --commit --push."]
    pending.append("Check logged-out access, solo eligibility and Unstop limits before submitting.")
    status = {key: not fixture for key in ("data_hydrated", "real_model_trained", "temporal_test_complete",
              "creator_average_complete", "llm_baseline_complete", "interval_check_complete", "portfolio_replay_complete")}
    status.update(code_complete=True, parity_passed=True, deployment_verified=deployed and not fixture,
                  development_deployment_verified=fixture and deployed,
                  live_language_verified=live, report_final=ready, video_final=recorded and deployed and not fixture,
                  submission_zip_ready=ready, pending_manual_actions=pending)
    save(STATUS, status)
    print("\nRemaining manual actions")
    for item in pending:
        print(" -", item)


def render(args, bundle, work, manifest, metrics):
    deployed, live = False, False
    site, video = args.site_url, args.video_url
    bench = read(work / "bench.json")
    if site:
        check_link(REPO)
        check_link(site)
        require(urlsplit(site).path in ("", "/") and not urlsplit(site).query, "Use the deployed app root URL")
        os.environ["BACKED_SCREEN_DIR"] = str(work)
        smoke = npm("smoke", site, "--live", capture=True)
        require(smoke["mode"] == ("development" if args.fixture else "real"), "Deployment mode mismatch")
        deployed = True
        live = smoke.get("live") is True
        bench["latency_ms"] = smoke.get("latency_ms")
        if video:
            check_link(video, movie=True)
    DEST.mkdir(exist_ok=True)
    cache_path = work / "media.json"
    cache = read(cache_path) if cache_path.exists() else {}
    movie = DEST / f"{FILM}.mp4"
    key = {"fingerprint": fingerprint(bundle), "site": site}
    assets = [movie, work / "demo.json", work / "plan.png", DEST / f"{FILM}.txt", DEST / f"{FILM}.srt"]
    fresh = (all(cache.get(k) == v for k, v in key.items()) and all(
        p.is_file() and cache.get("files", {}).get(p.name) == digest(p) for p in assets))
    if not fresh or args.record_demo:
        require(args.phase != "links", "Recording absent or stale. Re-run assets before uploading a new video.")
        # A freshly verified demo address may be added to an existing local
        # walkthrough. Only the caption strip and report need that link.
        reuse = (args.fixture and not args.record_demo and cache.get("fingerprint") == key["fingerprint"]
                 and all(p.is_file() and cache.get("files", {}).get(p.name) == digest(p)
                         for p in [work / "demo.webm", work / "demo.json", work / "plan.png"]))
        if not reuse:
            # Serve the verified build locally for predictable caption timing.
            # The public deployment has its own live browser check above.
            with local_site() as base:
                npm("capture", base, work)
        demo = read(work / "demo.json")
        require(demo["model_version"] == manifest["model_version"], "Wrong model in captured application")
        scan(json.dumps(demo, ensure_ascii=False), "demo")
        encode(DEST, work, demo, metrics, args.fixture, site)
        save(cache_path, {**key, "files": {p.name: digest(p) for p in [*assets, work / "demo.webm"]}})
    demo = read(work / "demo.json")
    duration = probe(movie, media_tools()[1])
    # Reuse the same measured latency for URL-only reruns of a completed release.
    recorded_bench = work / "verified-bench.json"
    if live:
        if recorded_bench.exists() and read(recorded_bench).get("key") == key:
            bench = read(recorded_bench)["bench"]
        else:
            save(recorded_bench, {"key": key, "bench": bench})
    ready = bool(deployed and live and video and not args.fixture)
    pdf = report(DEST, work, manifest, metrics, bench, demo, site, video, args.fixture, live,
                 read(bundle / "data_readiness.json"))
    package(DEST, pdf, manifest, metrics, args.fixture, site, video, ready, duration, args.include_mp4)
    mark(args.fixture, deployed, live, True, ready)
    if args.phase == "links":
        require(ready, "Live language or public deployment unavailable. Draft only.")
        if args.commit:
            page = ROOT / "README.md"
            text = page.read_text(encoding="utf8")
            marker = "<!-- demo-link -->"
            link = f"[Watch the two-minute demo](<{video}>)"
            require(text.count(marker) == 1 or link in text, "Review README video link")
            save(page, text.replace(marker, link))
    if site:
        print("Application", site)
    if video:
        print("Video", video)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("model", "assets", "links"),
                        help="No phase imports the supplied archive and generates a local draft")
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--site-url", type=lambda x: x.rstrip("/"))
    parser.add_argument("--video-url")
    parser.add_argument("--record-demo", action="store_true", help="Force a fresh capture during asset generation")
    parser.add_argument("--include-mp4", action="store_true", help="Also include the MP4 when a video link is available")
    parser.add_argument("--fixture", action="store_true", help="Exercise only the development path. Never installs production.")
    parser.add_argument("--preflight", action="store_true", help="Check all installed dependencies and exit")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args(argv)
    if args.preflight:
        return args
    require(not args.push or args.commit, "Use --push with --commit")
    require(not args.commit or args.phase in ("model", "links"), "Only model and links can commit")
    require(not args.record_demo or args.phase in (None, "assets"), "Record during assets")
    if args.fixture:
        require(not (args.commit or args.video_url or args.phase),
                "Fixture mode only writes local drafts")
    elif args.phase in ("assets", "links"):
        require(args.site_url and not args.artifact, "Use the deployed --site-url and installed model")
        require(bool(args.video_url) == (args.phase == "links"), "Only links requires --video-url")
    else:
        require(args.artifact and not args.site_url and not args.video_url, "Provide --artifact for the model phase")
    return args


def main(args):
    preflight()
    if args.preflight:
        return
    # Restore complete history before looking for the two release commits.
    if git("rev-parse", "--is-shallow-repository") == "true":
        guard(0)
    model_done = not args.fixture and committed("model")
    links_done = not args.fixture and committed("links")
    guard(int(not model_done) + int(not links_done))
    if args.commit:
        check_branch()
    if args.phase in ("assets", "links"):
        require(model_done, "Publish the model phase before verifying deployment")
        remote_model()
    elif not args.fixture and model_done:
        require(args.phase == "model" and args.commit, "Model phase already published. Use assets or links.")
    require(not links_done or args.phase == "links", "Both release commits already exist")
    work = WORK / ("fixture" if args.fixture else "production")
    work.mkdir(parents=True, exist_ok=True)
    bundle = DEVELOPMENT if args.fixture else PRODUCTION
    bundle.parent.mkdir(exist_ok=True)
    os.environ["BACKED_DEMO_MODE"] = "development" if args.fixture else "real"
    if args.fixture:
        candidate = ROOT / "private/fixture/backed_artifacts.zip"
        args.artifact = args.artifact or (candidate if candidate.exists() else None)
        require(not PRODUCTION.exists(), "Run fixtures before production import or in a clean development checkout")
    with tempfile.TemporaryDirectory(dir=bundle.parent, prefix=".import-") as directory:
        stage = Path(directory) / "bundle"
        source = bundle
        if args.artifact:
            unpack(args.artifact.resolve(), stage)
            source = stage
        manifest, metrics = validate(source, fixture=args.fixture)
        os.environ["BACKED_EXPECTED_MODEL"] = manifest["model_version"]
        npm("parity", source)
        if source != bundle and (args.fixture or model_done):
            require(read(bundle / "manifest.json")["checksums"] == manifest["checksums"],
                    "Validated archive differs from installed release")
            source = bundle
        changed = source != bundle
        with installing(source, bundle) if changed else contextlib.nullcontext():
            stamp = work / "built.json"
            if not stamp.exists() or read(stamp)["fingerprint"] != fingerprint(bundle) or not (work / "bench.json").exists() or (
                    not args.site_url and not (ROOT / ".next/BUILD_ID").exists()):
                require(args.phase != "links", "Re-run assets for this application version")
                build(bundle, work)
            if args.phase == "model":
                if not model_done:
                    measured_docs(manifest, metrics)
                    mark(False)
                print("Validated production bundle", bundle)
            else:
                render(args, bundle, work, manifest, metrics)
    if args.commit:
        release_commit(args.phase, args.push)
    elif args.phase == "model":
        print("Local only. Repeat model with --commit --push before deployment.")


if __name__ == "__main__":
    try:
        main(parse_args())
    except (ValueError, AssertionError, TypeError, KeyError, OSError, zipfile.BadZipFile,
            subprocess.CalledProcessError, requests.RequestException) as exc:
        sys.exit(f"Release stopped. {exc}")
