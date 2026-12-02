"""Compare two separately executed Q-CORE reproduction run directories.

A PASS means the archived inputs and outputs agree under a strict comparison.
It does not prove that the simulator or decoder is scientifically correct.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ARRAY_KEYS = (
    "calibration_detectors",
    "calibration_observables",
    "holdout_detectors",
    "holdout_observables",
)


def _load_run(directory: str | Path):
    import numpy as np
    root = Path(directory)
    result = json.loads((root / "benchmark_result.json").read_text())
    audit = json.loads((root / "independent_audit.json").read_text())
    raw_path = root / result["raw_samples"]["file"]
    if not raw_path.is_file():
        raise FileNotFoundError(f"raw sample archive missing: {raw_path}")
    with np.load(raw_path, allow_pickle=False) as archive:
        arrays = {key: archive[key].copy() for key in ARRAY_KEYS}
    return result, audit, arrays


def compare_run_directories(run_a: str | Path, run_b: str | Path) -> dict[str, Any]:
    """Strictly compare two separately produced run directories."""
    import numpy as np

    errors: list[str] = []
    warnings: list[str] = []
    try:
        a, audit_a, arrays_a = _load_run(run_a)
        b, audit_b, arrays_b = _load_run(run_b)
    except Exception as exc:
        return {
            "comparison_status": "FAIL",
            "errors": [f"could not load run: {type(exc).__name__}: {exc}"],
            "warnings": warnings,
            "interpretation": "No reproducibility conclusion can be drawn.",
        }

    if audit_a.get("audit_status") != "PASS":
        errors.append("run A benchmark audit did not PASS")
    if audit_b.get("audit_status") != "PASS":
        errors.append("run B benchmark audit did not PASS")

    keys = ("experiment", "code", "distance", "rounds", "physical_error_rate", "decoder")
    for key in keys:
        if a.get(key) != b.get(key):
            errors.append(f"experiment parameter differs: {key}")

    for section in ("calibration", "holdout"):
        for key in ("shots", "seed"):
            if (a.get(section) or {}).get(key) != (b.get(section) or {}).get(key):
                errors.append(f"{section} parameter differs: {key}")

    va = a.get("software_versions") or {}
    vb = b.get("software_versions") or {}
    for key in ("python", "stim", "pymatching", "numpy"):
        if va.get(key) != vb.get(key):
            errors.append(f"software version differs: {key}")

    array_reports = {}
    for key in ARRAY_KEYS:
        aa, bb = arrays_a[key], arrays_b[key]
        same_shape = aa.shape == bb.shape
        same_values = bool(same_shape and np.array_equal(aa, bb))
        array_reports[key] = {
            "shape_a": list(aa.shape),
            "shape_b": list(bb.shape),
            "exact_match": same_values,
        }
        if not same_values:
            errors.append(f"raw sample array differs: {key}")

    ha = (a.get("holdout") or {})
    hb = (b.get("holdout") or {})
    for key in ("errors", "shots", "logical_error_rate", "wilson_interval"):
        if ha.get(key) != hb.get(key):
            errors.append(f"holdout result differs: {key}")

    if a.get("raw_samples", {}).get("sha256") == b.get("raw_samples", {}).get("sha256"):
        warnings.append("raw archive byte hashes match exactly; array equality is also checked separately")

    return {
        "comparison_status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "array_comparisons": array_reports,
        "holdout": {
            "errors_run_a": ha.get("errors"),
            "errors_run_b": hb.get("errors"),
            "logical_error_rate_run_a": ha.get("logical_error_rate"),
            "logical_error_rate_run_b": hb.get("logical_error_rate"),
        },
        "interpretation": (
            "Exact reproducibility across two run directories with the same declared "
            "software versions, parameters, seeds, raw arrays, and holdout result. "
            "This is a repeated execution of the same software stack, not an independent "
            "implementation or hardware reproduction."
        ),
    }
