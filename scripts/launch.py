"""Cross-platform entry point. Invoke with Python from the repo or any directory."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run(list(map(str, args)), check=True, cwd=ROOT)


def locked_node_install():
    lock = ROOT / "package-lock.json"
    installed = ROOT / "node_modules/.package-lock.json"
    # npm creates a hidden lock when installing. An existing clean locked install can be reused.
    if installed.exists() and installed.stat().st_mtime >= lock.stat().st_mtime:
        expected = json.loads(lock.read_text(encoding="utf8"))["packages"]
        packages = json.loads(installed.read_text(encoding="utf8"))["packages"]
        if packages and all(expected.get(k, {}).get("version") == v.get("version")
                            for k, v in packages.items()) and all(
                (ROOT / "node_modules" / name / "package.json").exists()
                for name in (*expected[""]["dependencies"], *expected[""]["devDependencies"])):
            return
    run(shutil.which("npm.cmd" if os.name == "nt" else "npm"), "ci")


def main():
    node = subprocess.check_output(["node", "-p", "process.versions.node"], text=True).strip()
    if not node.startswith("22."):
        raise SystemExit(f"Node 22.x required. Found {node}.")
    uv = shutil.which("uv")
    if not PYTHON.exists():
        if uv:
            run(uv, "venv", "--python", "3.11", ENV)
        else:
            run(sys.executable, "-m", "venv", ENV)
    fingerprint = hashlib.sha256((ROOT / "requirements-release.txt").read_bytes()
                                 + (ROOT / "pyproject.toml").read_bytes()).hexdigest()
    stamp = ENV / ".release-dependencies"
    if not stamp.exists() or stamp.read_text() != fingerprint:
        installer = [uv, "pip", "install", "--python", PYTHON] if uv else [PYTHON, "-m", "pip", "install"]
        run(*installer, "-r", "requirements-release.txt")
        run(*installer, "--no-deps", "-e", ".")
        stamp.write_text(fingerprint)
    locked_node_install()
    run("node", "node_modules/playwright/cli.js", "install", "chromium")
    args = sys.argv[1:]
    if "--artifact" in args:
        idx = args.index("--artifact") + 1
        if len(args) > idx:
            args[idx] = str(Path(args[idx]).resolve())
    return subprocess.call([str(PYTHON), "scripts/finalize.py", *args], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
