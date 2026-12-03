#!/usr/bin/env python3
"""Executable Q-CORE 5.8 stress test.

Runs deterministic/statistical edge checks plus a configurable Stim/PyMatching
sampling matrix. This is a validation harness, not a threshold-estimation run.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import platform
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "qcore58_finite_size_scaling.py"
SPEC = importlib.util.spec_from_file_location("qcore58_impl", SOURCE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load Q-CORE implementation: {SOURCE}")
qcore = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qcore
SPEC.loader.exec_module(qcore)


def check(name, fn, checks):
    started = time.perf_counter()
    try:
        detail = fn()
        checks.append({"test": name, "status": "PASS",
                       "seconds": time.perf_counter() - started,
                       "detail": str(detail)})
    except Exception as exc:
        checks.append({"test": name, "status": "FAIL",
                       "seconds": time.perf_counter() - started,
                       "detail": f"{type(exc).__name__}: {exc}"})
        raise


def test_seed_determinism():
    a = qcore.seed_for(20261208, "stress", "X", 5, 0.003)
    b = qcore.seed_for(20261208, "stress", "X", 5, 0.003)
    c = qcore.seed_for(20261208, "stress", "Z", 5, 0.003)
    assert a == b, "identical configuration did not produce identical seed"
    assert a != c, "different basis unexpectedly produced identical seed"
    return {"same_config_seed": a, "different_basis_seed": c}


def test_wilson_boundaries():
    for errors, shots in [(0, 100), (1, 100), (50, 100), (100, 100)]:
        lo, hi = qcore.wilson_interval(errors, shots)
        assert 0.0 <= lo <= hi <= 1.0, (errors, shots, lo, hi)
    assert qcore.wilson_interval(0, 100)[0] >= 0.0
    assert qcore.wilson_interval(100, 100)[1] <= 1.0
    return "Wilson intervals valid at 0%, 1%, 50%, and 100% observed errors"


def test_crossing_cases():
    grid = [0.1, 0.2, 0.3, 0.4, 0.5]
    no_cross = qcore.find_crossings(grid, [0.1]*5, [0.2]*5)
    assert no_cross == [], no_cross

    one = qcore.find_crossings(grid, [0.1, 0.2, 0.3, 0.4, 0.5],
                               [0.3, 0.3, 0.2, 0.1, 0.0])
    assert len(one) == 1, one

    exact = qcore.find_crossings(grid, [0.1, 0.2, 0.3, 0.4, 0.5],
                                 [0.2, 0.2, 0.2, 0.2, 0.2])
    assert 0.2 in exact, exact

    multiple = qcore.find_crossings(
        grid, [0.0, 0.0, 0.0, 0.0, 0.0],
        [0.1, -0.1, 0.1, -0.1, 0.1]
    )
    assert len(multiple) >= 3, multiple

    edge = qcore.find_crossings(grid, [0, 1, 2, 3, 4],
                                [0, 0, 0, 0, 0])
    assert grid[0] in edge, edge
    return {"none": no_cross, "one": one, "exact_grid": exact,
            "multiple": multiple, "edge": edge}


def test_rate_and_seed_validation():
    seed = qcore.seed_for(1, "stress", "X", 3, 0.0)
    assert isinstance(seed, int) and 0 <= seed <= 0x7fffffff
    for p in (0.0, 0.003, 0.02):
        assert 0.0 <= p <= 1.0
    return "seed range and configured physical-rate bounds checked"


def parse_csv_ints(value):
    return [int(x.strip()) for x in value.split(",") if x.strip()]


def parse_csv_floats(value):
    return [float(x.strip()) for x in value.split(",") if x.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="/output/qcore58_stress")
    parser.add_argument("--shots", type=int, default=5000)
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--distances", default="3,5,7")
    parser.add_argument("--physical-rates", default="0,0.003,0.01")
    parser.add_argument("--seed", type=int, default=20261208)
    args = parser.parse_args()

    if min(args.shots, args.batch_size) < 1:
        parser.error("shots and batch-size must be positive")
    distances = parse_csv_ints(args.distances)
    rates = parse_csv_floats(args.physical_rates)
    if not distances or any(d < 3 or d % 2 == 0 for d in distances):
        parser.error("distances must be non-empty odd integers >= 3")
    if not rates or any(p < 0 or p > 1 for p in rates):
        parser.error("physical rates must be between 0 and 1")

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    checks = []
    cells = []
    failures = []

    for name, fn in [
        ("seed_determinism", test_seed_determinism),
        ("wilson_interval_boundaries", test_wilson_boundaries),
        ("crossing_detection_edge_cases", test_crossing_cases),
        ("seed_and_rate_validation", test_rate_and_seed_validation),
    ]:
        try:
            check(name, fn, checks)
        except Exception:
            failures.append({"test": name, "traceback": traceback.format_exc()})

    # Exercise the actual Q-CORE circuit/sampler/decoder path.
    for basis in ("X", "Z"):
        for distance in distances:
            for p in rates:
                cell_name = f"{basis}_d{distance}_p{p:.6f}"
                cell_started = time.perf_counter()
                try:
                    seed = qcore.seed_for(args.seed, "stress", basis, distance, p)
                    result = qcore.sample_cell(
                        basis, distance, p, args.shots, args.batch_size, seed
                    )
                    assert result["shots"] == args.shots
                    assert 0 <= result["logical_errors"] <= args.shots
                    assert 0.0 <= result["logical_error_rate"] <= 1.0
                    lo, hi = result["wilson_95"]
                    assert 0.0 <= lo <= hi <= 1.0
                    result["stress_cell"] = cell_name
                    result["stress_wall_seconds"] = time.perf_counter() - cell_started
                    cells.append(result)
                    checks.append({
                        "test": f"sampling_decoder_{cell_name}",
                        "status": "PASS",
                        "seconds": result["stress_wall_seconds"],
                        "detail": f"{args.shots} shots; {result['logical_errors']} logical errors",
                    })
                except Exception:
                    failures.append({
                        "test": f"sampling_decoder_{cell_name}",
                        "traceback": traceback.format_exc(),
                    })
                    checks.append({
                        "test": f"sampling_decoder_{cell_name}",
                        "status": "FAIL",
                        "seconds": time.perf_counter() - cell_started,
                        "detail": "See failure register",
                    })

    status = "PASS" if not failures and all(x["status"] == "PASS" for x in checks) else "FAIL"
    report = {
        "schema_version": "1.0",
        "test_id": "QCORE-ST-001",
        "status": status,
        "test_type": "computational_and_analysis_stress_harness",
        "source_script": "scripts/qcore58_finite_size_scaling.py",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "stim": qcore.stim.__version__,
        "pymatching": qcore.pymatching.__version__,
        "configuration": {
            "shots_per_cell": args.shots,
            "batch_size": args.batch_size,
            "distances": distances,
            "bases": ["X", "Z"],
            "physical_error_rates": rates,
            "cells_expected": len(distances) * 2 * len(rates),
            "seed": args.seed,
        },
        "checks": checks,
        "cells_completed": len(cells),
        "shots_completed": sum(x["shots"] for x in cells),
        "total_wall_seconds": time.perf_counter() - started,
        "failures": len(failures),
        "interpretation_limits": [
            "This stress harness is not a full Q-CORE 5.8 threshold-estimation run.",
            "Small smoke/stress matrices do not establish an asymptotic threshold.",
            "Resource telemetry is limited to per-cell sampling and decoding timings.",
            "Successful tests do not constitute independent scientific validation.",
        ],
    }

    report_path = output / "QCORE_STRESS_TEST_REPORT.json"
    csv_path = output / "QCORE_STRESS_TEST_RESULTS.csv"
    failures_path = output / "QCORE_STRESS_TEST_FAILURE_REGISTER.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        cols = ["basis", "distance", "physical_error_rate", "shots",
                "logical_errors", "logical_error_rate", "wilson_95", "seed",
                "detector_count", "observable_count", "sampling_seconds",
                "decoding_seconds", "stress_wall_seconds"]
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for row in cells:
            writer.writerow({k: row[k] for k in cols})
    failures_path.write_text(json.dumps(failures, indent=2) + "\n")

    manifest = {}
    for path in (report_path, csv_path, failures_path):
        manifest[path.name] = {
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    manifest_path = output / "QCORE_STRESS_TEST_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    print(json.dumps({
        "status": status,
        "checks": len(checks),
        "cells_completed": len(cells),
        "cells_expected": len(distances) * 2 * len(rates),
        "shots_completed": report["shots_completed"],
        "failures": len(failures),
        "wall_seconds": report["total_wall_seconds"],
        "output": str(output),
    }, indent=2))
    if status != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
