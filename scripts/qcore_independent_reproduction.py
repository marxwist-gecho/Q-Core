#!/usr/bin/env python3
"""Independent deterministic reproduction of the Q-CORE matrix.

Does not import qcore.reproduction, qcore.surface_code_benchmark, or
qcore.matrix_analysis. Reconstructs circuits, resamples both splits, rebuilds
PyMatching, and compares regenerated arrays and decoded counts.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
from pathlib import Path

import numpy as np
import stim
import pymatching


def wilson(errors: int, shots: int, confidence: float = 0.95) -> list[float]:
    z_values = {0.90: 1.6448536269514722, 0.95: 1.959963984540054,
                0.99: 2.5758293035489004}
    if confidence not in z_values or shots <= 0 or not 0 <= errors <= shots:
        raise ValueError("invalid Wilson interval inputs")
    z = z_values[confidence]
    p = errors / shots
    den = 1.0 + z * z / shots
    centre = (p + z * z / (2 * shots)) / den
    half = z * math.sqrt(p * (1 - p) / shots + z * z / (4 * shots * shots)) / den
    return [0.0 if errors == 0 else max(0.0, centre-half),
            1.0 if errors == shots else min(1.0, centre+half)]


def reproduce_cell(cell: dict, root: Path) -> dict:
    cid = cell["cell_id"]
    result = json.loads((root / cid / "benchmark_result.json").read_text(encoding="utf-8"))
    d = int(cell["distance"])
    rounds = int(cell["rounds"])
    p = float(cell["physical_error_rate"])
    cal_n = int(cell["calibration_shots"])
    hold_n = int(cell["holdout_shots"])
    cal_seed = int(cell["calibration_seed"])
    hold_seed = int(cell["holdout_seed"])

    circuit = stim.Circuit.generated(
        "surface_code:rotated_memory_x",
        distance=d,
        rounds=rounds,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        after_reset_flip_probability=p,
        before_measure_flip_probability=p,
    )
    dem = circuit.detector_error_model(decompose_errors=True)
    decoder = pymatching.Matching.from_detector_error_model(dem)

    cal_det, cal_obs = circuit.compile_detector_sampler(seed=cal_seed).sample(
        shots=cal_n, separate_observables=True
    )
    hold_det, hold_obs = circuit.compile_detector_sampler(seed=hold_seed).sample(
        shots=hold_n, separate_observables=True
    )
    decoded = decoder.decode_batch(hold_det)
    errors = int(np.count_nonzero(np.any(decoded != hold_obs, axis=1)))
    rate = errors / hold_n
    interval = wilson(errors, hold_n, float(result["holdout"]["confidence_level"]))

    array_checks = {}
    with np.load(root / cid / "raw_samples.npz", allow_pickle=False) as archived:
        for name, regenerated in {
            "calibration_detectors": cal_det,
            "calibration_observables": cal_obs,
            "holdout_detectors": hold_det,
            "holdout_observables": hold_obs,
        }.items():
            stored = archived[name]
            array_checks[name] = bool(
                stored.shape == regenerated.shape
                and stored.dtype == regenerated.dtype
                and np.array_equal(stored, regenerated)
            )

    recorded_errors = int(result["holdout"]["errors"])
    recorded_rate = float(result["holdout"]["logical_error_rate"])
    recorded_interval = [float(x) for x in result["holdout"]["wilson_interval"]]
    return {
        "cell_id": cid,
        "raw_arrays_exact_match": all(array_checks.values()),
        "array_checks": array_checks,
        "independently_decoded_errors": errors,
        "recorded_errors": recorded_errors,
        "error_count_match": errors == recorded_errors,
        "independent_logical_error_rate": rate,
        "recorded_logical_error_rate": recorded_rate,
        "rate_match": math.isclose(rate, recorded_rate, rel_tol=0, abs_tol=1e-15),
        "independent_wilson_interval": interval,
        "recorded_wilson_interval": recorded_interval,
        "wilson_match": all(math.isclose(a, b, rel_tol=0, abs_tol=1e-14)
                            for a, b in zip(interval, recorded_interval)),
        "calibration_samples": cal_n,
        "holdout_samples": hold_n,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix-dir", default="/output/benchmark_matrix")
    args = parser.parse_args()
    root = Path(args.matrix_dir)
    plan = json.loads((root / "matrix_plan.json").read_text(encoding="utf-8"))
    results = [reproduce_cell(cell, root) for cell in plan["cells"]]
    all_pass = all(
        item["raw_arrays_exact_match"] and item["error_count_match"]
        and item["rate_match"] and item["wilson_match"] for item in results
    )
    report = {
        "independent_reproduction_status": "PASS" if all_pass else "FAIL",
        "method": "separate implementation; regenerated seeded Stim samples; independently rebuilt PyMatching decoder",
        "qcore_modules_imported": False,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "stim": stim.__version__,
        "pymatching": pymatching.__version__,
        "planned_cells": len(plan["cells"]),
        "passed_cells": sum(1 for x in results if x["raw_arrays_exact_match"]
                            and x["error_count_match"] and x["rate_match"] and x["wilson_match"]),
        "calibration_shots_total": sum(x["calibration_samples"] for x in results),
        "holdout_shots_total": sum(x["holdout_samples"] for x in results),
        "cells": results,
        "scope_limitations": [
            "independent code path, but same pinned Stim/PyMatching libraries and runner environment",
            "reproduces this synthetic simulator experiment, not external hardware data",
            "does not establish a fault-tolerance threshold or quantum advantage",
        ],
    }
    (root / "independent_reproduction.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 0 if all_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
