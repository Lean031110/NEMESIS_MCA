#!/usr/bin/env python3
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from patio_lab.runner import ExperimentRunner

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run deterministic Patio-Lab 0")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--frames", type=int, default=3)
    parser.add_argument("--out", default="runs/patio-default")
    args = parser.parse_args()
    manifest, summary = ExperimentRunner(args.seed, args.out).run(args.frames)
    print("run_id=" + manifest["run_id"])
    print("frames=" + str(summary["frames"]))
