"""Count the entire commit graph, including every merge parent."""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def guard(reserve):
    if git("rev-parse", "--is-shallow-repository") == "true":
        git("fetch", "--unshallow", "origin")
        if git("rev-parse", "--is-shallow-repository") == "true":
            raise SystemExit("History remains shallow. Cannot check release budget.")
    unborn = subprocess.run(["git","rev-parse","--quiet","--verify","HEAD"], cwd=ROOT,
                            stdout=subprocess.DEVNULL).returncode
    if unborn and git("rev-list", "--count", "--all") != "0":
        raise SystemExit("Missing HEAD in nonempty repository.")
    count = 0 if unborn else int(git("rev-list", "--count", "HEAD"))
    print(f"{count} reachable commits, {reserve} reserved (ceiling 23)")
    if reserve < 0 or count + reserve > 23:
        raise SystemExit("Insufficient commit budget.")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reserve", type=int, default=2)
    guard(parser.parse_args().reserve)
