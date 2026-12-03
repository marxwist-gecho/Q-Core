"""Evidence-gated analysis for completed Q-CORE benchmark matrices."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .reproduction import audit_reproduction_dir


def analyze_matrix(matrix_dir: str | Path, output_dir: str | Path | None = None) -> dict[str, Any]:
    """Analyze only a complete matrix whose every cell passes its artifact audit.

    Trends are descriptive. No threshold crossing or decoder superiority is inferred.
    """
    root = Path(matrix_dir)
    plan_path = root / "matrix_plan.json"
    summary_path = root / "matrix_summary.json"
    if not plan_path.is_file() or not summary_path.is_file():
        raise FileNotFoundError("matrix_plan.json and matrix_summary.json are required")
    plan = json.loads(plan_path.read_text())
    summary = json.loads(summary_path.read_text())

    planned = plan.get("cells") or []
    summary_cells = summary.get("cell_results") or []
    if not planned or len(summary_cells) != len(planned):
        raise ValueError("matrix is incomplete: summary cell count does not match plan")
    if summary.get("matrix_status") != "PASS":
        raise ValueError("matrix status is not PASS; partial results cannot be promoted")

    rows = []
    for cell in planned:
        cid = cell["cell_id"]
        cell_dir = root / cid
        audit = audit_reproduction_dir(cell_dir)
        if audit.get("audit_status") != "PASS":
            raise ValueError(f"cell {cid} failed artifact or benchmark audit")
        result = json.loads((cell_dir / "benchmark_result.json").read_text())
        if result.get("status") != "EXECUTED":
            raise ValueError(f"cell {cid} is not marked EXECUTED")
        if result.get("distance") != cell["distance"]:
            raise ValueError(f"cell {cid} distance does not match predeclared plan")
        if result.get("physical_error_rate") != cell["physical_error_rate"]:
            raise ValueError(f"cell {cid} physical error rate does not match plan")
        if result.get("calibration", {}).get("seed") != cell["calibration_seed"]:
            raise ValueError(f"cell {cid} calibration seed does not match plan")
        if result.get("holdout", {}).get("seed") != cell["holdout_seed"]:
            raise ValueError(f"cell {cid} holdout seed does not match plan")

        h = result["holdout"]
        rows.append({
            "cell_id": cid,
            "distance": result["distance"],
            "rounds": result["rounds"],
            "physical_error_rate": result["physical_error_rate"],
            "holdout_shots": h["shots"],
            "logical_errors": h["errors"],
            "logical_error_rate": h["logical_error_rate"],
            "wilson_low": h["wilson_interval"][0],
            "wilson_high": h["wilson_interval"][1],
            "stim_version": result["software_versions"]["stim"],
            "pymatching_version": result["software_versions"]["pymatching"],
        })

    rows.sort(key=lambda x: (x["physical_error_rate"], x["distance"]))
    descriptive = []
    rates = sorted({r["physical_error_rate"] for r in rows})
    distances = sorted({r["distance"] for r in rows})
    for p in rates:
        group = [r for r in rows if r["physical_error_rate"] == p]
        ordered = sorted(group, key=lambda x: x["distance"])
        observed_nonincreasing = all(
            ordered[i+1]["logical_error_rate"] <= ordered[i]["logical_error_rate"]
            for i in range(len(ordered)-1)
        )
        descriptive.append({
            "physical_error_rate": p,
            "logical_error_rate_by_distance": [
                {"distance": r["distance"], "rate": r["logical_error_rate"],
                 "wilson_interval": [r["wilson_low"], r["wilson_high"]]}
                for r in ordered
            ],
            "observed_nonincreasing_with_distance": observed_nonincreasing,
            "interpretation": "descriptive finite-sample pattern only; not a threshold estimate",
        })

    report = {
        "analysis_status": "PASS",
        "matrix_cells": len(rows),
        "distances": distances,
        "physical_error_rates": rates,
        "results": rows,
        "distance_trends": descriptive,
        "scientific_limits": [
            "Stim circuit-level simulation, not hardware data",
            "one X-memory basis and one PyMatching MWPM decoder",
            "finite shot counts; Wilson intervals quantify binomial sampling uncertainty",
            "descriptive distance trends do not establish a fault-tolerance threshold",
            "no independent implementation or external research-group reproduction",
        ],
    }

    out = Path(output_dir) if output_dir else root
    out.mkdir(parents=True, exist_ok=True)
    (out / "matrix_analysis.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    with (out / "matrix_results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Q-CORE Benchmark Matrix Analysis",
        "",
        f"**Analysis status:** {report['analysis_status']}",
        f"**Audited cells:** {len(rows)}",
        f"**Distances:** {', '.join(map(str, distances))}",
        f"**Physical error probabilities:** {', '.join(map(str, rates))}",
        "",
        "| Distance | Physical error probability | Logical errors | Holdout shots | Logical error rate | Wilson interval |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['distance']} | {r['physical_error_rate']:.6g} | {r['logical_errors']} | "
            f"{r['holdout_shots']} | {r['logical_error_rate']:.8g} | "
            f"[{r['wilson_low']:.8g}, {r['wilson_high']:.8g}] |"
        )
    lines += ["", "## Interpretation limits", *[f"- {x}" for x in report["scientific_limits"]], ""]
    (out / "matrix_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    return report
