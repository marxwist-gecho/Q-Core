#!/usr/bin/env python3
"""Run the optional Stim/PyMatching benchmark and preserve evidence."""
import argparse
import json
from qcore.reproduction import run_reproduction, audit_reproduction_dir

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="reproduction_run")
parser.add_argument("--distance", type=int, default=3)
parser.add_argument("--rounds", type=int, default=None)
parser.add_argument("--p", type=float, default=0.003)
parser.add_argument("--calibration-shots", type=int, default=2000)
parser.add_argument("--holdout-shots", type=int, default=10000)
parser.add_argument("--calibration-seed", type=int, default=20261203)
parser.add_argument("--holdout-seed", type=int, default=20261204)
args = parser.parse_args()
try:
    result = run_reproduction(args.output, distance=args.distance, rounds=args.rounds,
        physical_error_rate=args.p, calibration_shots=args.calibration_shots,
        holdout_shots=args.holdout_shots, calibration_seed=args.calibration_seed,
        holdout_seed=args.holdout_seed)
    print(json.dumps({"audit_status": result["audit"]["audit_status"],
                      "artifacts": result["artifacts"]}, indent=2))
except Exception as exc:
    print(json.dumps({"status":"BLOCKED_OR_FAILED", "error_type":type(exc).__name__,
                      "error":str(exc)}, indent=2))
    raise SystemExit(2)
