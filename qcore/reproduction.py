"""Evidence-preserving execution wrapper for the Q-CORE surface-code benchmark.

This module does not claim independent scientific replication by itself. It preserves
raw sampled arrays, environment metadata and hashes so a later reviewer can rerun
and inspect the exact software-generated experiment.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path
from typing import Any

from .surface_code_benchmark import estimate_rate
from .benchmark_audit import audit_benchmark_result


def _version(distribution: str) -> str:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return "MISSING"


def environment_record() -> dict[str, Any]:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "stim": _version("stim"),
        "pymatching": _version("pymatching"),
        "numpy": _version("numpy"),
        "qcore": "5.0",
    }


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_reproduction(output_dir: str | Path, **benchmark_args) -> dict[str, Any]:
    """Execute one sampling pass, score it, and persist those exact raw arrays.

    Calibration and holdout are distinct sampler calls with distinct seeds.
    The metric is computed from the exact holdout arrays written to raw_samples.npz.
    Missing optional dependencies stop execution before an EXECUTED record exists.
    """
    distance = int(benchmark_args.get("distance", 3))
    rounds = benchmark_args.get("rounds")
    rounds = distance if rounds is None else int(rounds)
    physical_error_rate = float(benchmark_args.get("physical_error_rate", 0.003))
    calibration_shots = int(benchmark_args.get("calibration_shots", 2_000))
    holdout_shots = int(benchmark_args.get("holdout_shots", 10_000))
    calibration_seed = int(benchmark_args.get("calibration_seed", 20261203))
    holdout_seed = int(benchmark_args.get("holdout_seed", 20261204))
    confidence_level = float(benchmark_args.get("confidence_level", 0.95))

    if distance < 3 or distance % 2 == 0:
        raise ValueError("distance must be odd and >= 3")
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    if not 0 <= physical_error_rate < 0.5:
        raise ValueError("physical_error_rate must be in [0, 0.5)")
    if calibration_shots < 1 or holdout_shots < 1:
        raise ValueError("calibration_shots and holdout_shots must be >= 1")
    if calibration_seed == holdout_seed:
        raise ValueError("calibration and holdout seeds must differ")

    import numpy as np
    try:
        import stim
        import pymatching
    except ImportError as exc:
        raise RuntimeError(
            "Benchmark requires Stim and PyMatching. Install with "
            "`python -m pip install -r requirements-surface-code.txt`."
        ) from exc

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    circuit = stim.Circuit.generated(
        "surface_code:rotated_memory_x",
        distance=distance,
        rounds=rounds,
        after_clifford_depolarization=physical_error_rate,
        before_round_data_depolarization=physical_error_rate,
        after_reset_flip_probability=physical_error_rate,
        before_measure_flip_probability=physical_error_rate,
    )
    dem = circuit.detector_error_model(decompose_errors=True)
    matching = pymatching.Matching.from_detector_error_model(dem)

    # Exactly one sampling pass. These are the arrays archived and scored below.
    cal_sampler = circuit.compile_detector_sampler(seed=calibration_seed)
    cal_det, cal_obs = cal_sampler.sample(
        shots=calibration_shots, separate_observables=True
    )
    hold_sampler = circuit.compile_detector_sampler(seed=holdout_seed)
    hold_det, hold_obs = hold_sampler.sample(
        shots=holdout_shots, separate_observables=True
    )
    predictions = matching.decode_batch(hold_det)
    wrong = int(np.sum(np.any(predictions != hold_obs, axis=1)))
    rate = estimate_rate(wrong, holdout_shots, confidence_level)

    raw_path = out / "raw_samples.npz"
    np.savez_compressed(
        raw_path,
        calibration_detectors=cal_det,
        calibration_observables=cal_obs,
        holdout_detectors=hold_det,
        holdout_observables=hold_obs,
    )

    result = {
        "experiment": "stim_rotated_memory_x_pymatching_mwpm",
        "status": "EXECUTED",
        "code": "rotated_surface_code_memory_X",
        "distance": distance,
        "rounds": rounds,
        "physical_error_rate": physical_error_rate,
        "decoder": "PyMatching MWPM from Stim DEM",
        "calibration": {
            "shots": calibration_shots,
            "seed": calibration_seed,
            "detectors_shape": list(cal_det.shape),
            "observables_shape": list(cal_obs.shape),
            "purpose": "separate diagnostic sample; not used to fit this fixed-model MWPM decoder",
        },
        "holdout": {
            "shots": holdout_shots,
            "seed": holdout_seed,
            "detectors_shape": list(hold_det.shape),
            "observables_shape": list(hold_obs.shape),
            "errors": rate.errors,
            "logical_error_rate": rate.rate,
            "confidence_level": rate.confidence_level,
            "wilson_interval": [rate.interval_low, rate.interval_high],
        },
        "provenance": {
            "sampling_calls_separate": True,
            "seeds_distinct": True,
            "holdout_used_for_tuning": False,
            "hardware_data": False,
            "raw_dataset_reproduction": False,
        },
        "limitations": [
            "synthetic Stim circuit-level noise model",
            "single X-memory basis in this harness",
            "not a reproduction of AlphaQubit or Willow hardware results",
            "confidence interval reflects binomial sampling uncertainty only",
        ],
        "software_versions": {
            "python": platform.python_version(),
            "stim": _version("stim"),
            "pymatching": _version("pymatching"),
            "numpy": _version("numpy"),
        },
        "raw_samples": {
            "file": raw_path.name,
            "sha256": sha256_file(raw_path),
            "arrays": [
                "calibration_detectors", "calibration_observables",
                "holdout_detectors", "holdout_observables",
            ],
            "note": "The exact arrays used for holdout scoring are preserved from this single execution pass.",
        },
        "execution_environment": environment_record(),
    }

    result_path = out / "benchmark_result.json"
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\\n")
    audit = audit_benchmark_result(result)
    audit_path = out / "independent_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\\n")

    manifest = {}
    for file in (raw_path, result_path, audit_path):
        manifest[file.name] = {"sha256": sha256_file(file), "bytes": file.stat().st_size}
    manifest_path = out / "ARTIFACT_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n")

    return {"result": result, "audit": audit, "artifacts": manifest}


def audit_reproduction_dir(directory: str | Path) -> dict[str, Any]:
    """Verify artifact hashes, then independently re-audit the result JSON."""
    root = Path(directory)
    manifest = json.loads((root / "ARTIFACT_MANIFEST.json").read_text())
    hash_errors = []
    for name, meta in manifest.items():
        path = root / name
        if not path.is_file():
            hash_errors.append(f"missing artifact: {name}")
        elif sha256_file(path) != meta.get("sha256"):
            hash_errors.append(f"SHA256 mismatch: {name}")
        elif path.stat().st_size != meta.get("bytes"):
            hash_errors.append(f"byte-size mismatch: {name}")
    result = json.loads((root / "benchmark_result.json").read_text())
    audit = audit_benchmark_result(result)
    return {
        "audit_status": "PASS" if not hash_errors and audit["audit_status"] == "PASS" else "FAIL",
        "artifact_hash_errors": hash_errors,
        "benchmark_audit": audit,
        "interpretation": "Integrity and internal-consistency audit only; does not establish hardware validity or independent reproduction by a second implementation.",
    }
