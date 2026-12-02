"""Predeclared surface-code benchmark matrix orchestration."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_matrix(
    distances=(3, 5, 7),
    physical_error_rates=(0.001, 0.003, 0.005),
    calibration_shots=2_000,
    holdout_shots=10_000,
    base_seed=20261203,
) -> dict[str, Any]:
    distances = tuple(int(x) for x in distances)
    rates = tuple(float(x) for x in physical_error_rates)
    if not distances or any(d < 3 or d % 2 == 0 for d in distances):
        raise ValueError("distances must be a non-empty set of odd integers >= 3")
    if len(set(distances)) != len(distances):
        raise ValueError("distances must be unique")
    if not rates or any(not 0 <= p < 0.5 for p in rates):
        raise ValueError("physical_error_rates must be non-empty and in [0, 0.5)")
    if len(set(rates)) != len(rates):
        raise ValueError("physical_error_rates must be unique")
    if calibration_shots < 1 or holdout_shots < 1:
        raise ValueError("shot counts must be positive")

    cells = []
    index = 0
    for distance in distances:
        for p in rates:
            # Distinct deterministic seeds for each matrix cell and sample split.
            cal_seed = int(base_seed) + 2 * index
            hold_seed = cal_seed + 1
            cells.append({
                "cell_id": f"d{distance}_p{p:.6g}",
                "distance": distance,
                "rounds": distance,
                "physical_error_rate": p,
                "calibration_shots": int(calibration_shots),
                "holdout_shots": int(holdout_shots),
                "calibration_seed": cal_seed,
                "holdout_seed": hold_seed,
            })
            index += 1
    return {
        "schema_version": "1.0",
        "experiment": "stim_rotated_memory_x_pymatching_mwpm",
        "design": "full_factorial_distance_by_physical_error_rate",
        "calibration_role": "diagnostic_only",
        "holdout_role": "primary_scored_sample",
        "holdout_used_for_tuning": False,
        "cells": cells,
    }


def run_matrix(plan: dict[str, Any], output_dir: str | Path) -> dict[str, Any]:
    """Run each predeclared cell; abort summary PASS if any cell fails."""
    from .reproduction import run_reproduction, audit_reproduction_dir

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    cell_results = []
    for cell in plan["cells"]:
        cell_dir = root / cell["cell_id"]
        args = {
            "distance": cell["distance"],
            "rounds": cell["rounds"],
            "physical_error_rate": cell["physical_error_rate"],
            "calibration_shots": cell["calibration_shots"],
            "holdout_shots": cell["holdout_shots"],
            "calibration_seed": cell["calibration_seed"],
            "holdout_seed": cell["holdout_seed"],
        }
        try:
            run = run_reproduction(cell_dir, **args)
            audit = audit_reproduction_dir(cell_dir)
            cell_results.append({
                "cell_id": cell["cell_id"],
                "status": "PASS" if audit["audit_status"] == "PASS" else "FAIL",
                "audit_status": audit["audit_status"],
                "distance": cell["distance"],
                "physical_error_rate": cell["physical_error_rate"],
                "holdout_shots": cell["holdout_shots"],
                "logical_errors": run["result"]["holdout"]["errors"],
                "logical_error_rate": run["result"]["holdout"]["logical_error_rate"],
                "wilson_interval": run["result"]["holdout"]["wilson_interval"],
                "software_versions": run["result"]["software_versions"],
            })
            if audit["audit_status"] != "PASS":
                break
        except Exception as exc:
            cell_results.append({
                "cell_id": cell["cell_id"],
                "status": "BLOCKED_OR_FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            break

    complete = len(cell_results) == len(plan["cells"]) and all(
        item["status"] == "PASS" for item in cell_results
    )
    summary = {
        "schema_version": "1.0",
        "experiment": plan["experiment"],
        "matrix_status": "PASS" if complete else "INCOMPLETE_OR_FAILED",
        "planned_cells": len(plan["cells"]),
        "completed_cells": sum(1 for x in cell_results if x["status"] == "PASS"),
        "cell_results": cell_results,
        "interpretation": (
            "All planned cells executed and passed their per-run audits."
            if complete else
            "Matrix incomplete or failed. Do not interpret partial cells as a completed sweep."
        ),
        "limitations": [
            "Stim circuit-level noise simulation, not quantum hardware data",
            "one X-memory basis and one PyMatching MWPM decoder",
            "no independent decoder comparison in this matrix",
            "confidence intervals quantify binomial sampling uncertainty only",
        ],
    }
    (root / "matrix_plan.json").write_text(json.dumps(plan, indent=2, sort_keys=True) + "\\n")
    (root / "matrix_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\\n")
    return summary
