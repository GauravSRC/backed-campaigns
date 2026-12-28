"""CLI for the same private data pipeline used by the Kaggle notebook."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from backed_ml.data import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("private"))
    parser.add_argument("--output-root", type=Path, default=Path("private/prepared"))
    parser.add_argument("--max-requests", type=int, default=2100)
    parser.add_argument("--max-minutes", type=int, default=240)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--mode", choices=["metadata", "text_fusion"], default="metadata")
    args = parser.parse_args()
    _, ready, _ = prepare(args.data_root, args.output_root, args.max_requests, args.seed,
                          time.monotonic() + 60 * args.max_minutes, args.mode)
    print(json.dumps({k: ready[k] for k in ("status", "reason", "counts", "requests", "window_days")}, indent=2))
    print("Audit saved to", args.output_root / "data_readiness.json")
    return 0 if ready["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
