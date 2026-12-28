"""Create a pinned, output-free Kaggle notebook and a workstation-specific release guide."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import nbformat
import requests
from backed_ml.compat import hashes
from guard import ROOT, git, guard

NOTEBOOK = ROOT / "notebooks/01_backed_train_evaluate_export.ipynb"


def generate(site):
    count = guard(2)
    sha = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit intended tracked development changes first.")
    if git("ls-remote", "origin", "refs/heads/main").split()[0] != sha:
        raise SystemExit("Push this revision with git push origin HEAD:main")
    cfg = hashes(ROOT)
    public = f"https://raw.githubusercontent.com/GauravSRC/backed-campaigns/{sha}/configs/training.json"
    response = requests.get(public, timeout=30)
    response.raise_for_status()
    if response.content != (ROOT / "configs/training.json").read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit("Public config differs from the local file.")
    data = NOTEBOOK.read_text(encoding="utf8").replace("PASTE_FULL_TRAINING_SHA", sha)
    if cfg["config_hash"] not in data:
        raise SystemExit("Notebook does not match the pinned config")
    nb = nbformat.reads(data, as_version=4)
    nbformat.validate(nb)
    assert all(not c.get("outputs") for c in nb.cells)
    pinned = NOTEBOOK.with_suffix(".generated.ipynb")
    pinned.write_text(data, encoding="utf-8")
    lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf8"))
    versions = {p: lock["packages"]["node_modules/"+p]["version"] for p in
                ("next", "react", "@playwright/test", "@google/genai")}
    status = json.loads((ROOT / "release_status.json").read_text(encoding="utf8"))
    node = subprocess.check_output(["node", "-v"], text=True).strip()
    notebook_config = next(c.source for c in nb.cells if c.id == "config")
    block = chr(96)*3
    text = rf"""# Backed | Windows release guide

Checkout {ROOT}
Python {sys.executable} ({sys.version.split()[0]}), Node {node}, {versions}.
Public main verified at {sha}. Reachable commits {count}. Reserve two.
Configuration {cfg['config_hash']}. Training inputs {cfg['training_hash']}.

Read docs/MANUAL_ACTIONS.md for account, permission, retention and submission checks. Keep Kaggle private. Confirm the free quotas before running. Grant YOUTUBE_API_KEY and GEMINI_API_KEY as Kaggle secrets. Enable Internet and choose CPU for metadata.

Upload the prefilled notebook directly and run all cells without editing source.

{pinned}

{block}python
{notebook_config}
{block}

Download backed_artifacts.zip to your Windows Downloads folder. Preserve any previous private output for resume. Add GEMINI_API_KEY in .env.local and the matching Vercel production environment, without copying local Vercel credentials. Set the Vercel model to gemini-3.1-flash-lite. A model import can be retried after a failure.

{block}powershell
Set-Location -LiteralPath '{ROOT}'
python scripts/launch.py --phase model --artifact "$HOME\Downloads\backed_artifacts.zip" --commit --push
{block}

After a successful publish, deploy the trained release from this linked checkout on the existing Hobby team. This works independently of GitHub integration.

{block}powershell
.tools\node_modules\.bin\vercel.cmd deploy --prod --yes --scope gauravsrcs-projects
$env:BACKED_SITE='{site}'
python scripts/launch.py --phase assets --site-url "$env:BACKED_SITE"
{block}

Check the film and upload it to a public video page. Paste that link when prompted.

{block}powershell
$env:BACKED_VIDEO=Read-Host 'Public video URL'
python scripts/launch.py --phase links --site-url "$env:BACKED_SITE" --video-url "$env:BACKED_VIDEO" --commit --push
{block}

Review submission/completion.json. Submit only a ready submission/outlier_Backed_EnCode2027.zip after confirming eligibility. Target 5 January 2027. Listed deadline 6 January 2027 at 11:59 PM IST.

Status at handoff, before the external run

{block}json
{json.dumps(status, indent=2)}
{block}
"""
    (ROOT / "RUNBOOK.generated.md").write_text(text, encoding="utf8")
    print(sha, cfg, pinned, sep="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-url", required=True)
    generate(parser.parse_args().site_url)
