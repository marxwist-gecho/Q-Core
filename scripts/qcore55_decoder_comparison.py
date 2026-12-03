#!/usr/bin/env python3
"""Q-CORE 5.5 paired decoder-method validation.

Uses the already archived holdout detector samples; it does not resample or tune
on holdout data. Compares PyMatching MWPM with independent BP+OSD (STIMBPOSD)
on the same shots. The report's execution status means the comparison ran; it
never labels one decoder scientifically superior merely because its count is lower.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import platform
import time
from pathlib import Path

import numpy as np
import pymatching
import stim
from scipy.stats import binomtest
from stimbposd import BPOSD


def wilson(errors: int, shots: int, z: float = 1.959963984540054) -> list[float]:
    p = errors / shots
    den = 1 + z * z / shots
    centre = (p + z * z / (2 * shots)) / den
    half = z * math.sqrt(p * (1 - p) / shots + z * z / (4 * shots * shots)) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm family-wise adjusted p-values, returned in original order."""
    n = len(p_values)
    order = sorted(range(n), key=lambda i: p_values[i])
    adjusted = [0.0] * n
    running = 0.0
    for rank, idx in enumerate(order):
        value = min(1.0, (n - rank) * p_values[idx])
        running = max(running, value)
        adjusted[idx] = running
    return adjusted


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix-dir", default="/output/benchmark_matrix")
    parser.add_argument("--shots-per-cell", type=int, default=2000)
    parser.add_argument("--max-bp-iters", type=int, default=20)
    parser.add_argument("--osd-order", type=int, default=0)
    args = parser.parse_args()
    if args.shots_per_cell < 1 or args.max_bp_iters < 1 or args.osd_order < 0:
        parser.error("shots-per-cell and max-bp-iters must be positive; osd-order >= 0")

    root = Path(args.matrix_dir)
    plan_path = root / "matrix_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    results = []
    raw_input_hashes = {}
    p_values = []

    for cell in plan["cells"]:
        cid = cell["cell_id"]
        cell_dir = root / cid
        raw_path = cell_dir / "raw_samples.npz"
        raw_input_hashes[cid] = sha256(raw_path)
        with np.load(raw_path, allow_pickle=False) as data:
            dets = data["holdout_detectors"]
            obs = data["holdout_observables"]
            n = min(args.shots_per_cell, int(dets.shape[0]))
            dets = dets[:n]
            obs = obs[:n]

        d = int(cell["distance"])
        rounds = int(cell["rounds"])
        p = float(cell["physical_error_rate"])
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

        start = time.perf_counter()
        mwpm = pymatching.Matching.from_detector_error_model(dem)
        mwpm_pred = mwpm.decode_batch(dets)
        mwpm_seconds = time.perf_counter() - start

        start = time.perf_counter()
        bp_osd = BPOSD(
            dem,
            max_bp_iters=args.max_bp_iters,
            bp_method="product_sum",
            osd_order=args.osd_order,
            osd_method="osd_0",
        )
        bposd_pred = bp_osd.decode_batch(dets)
        bposd_seconds = time.perf_counter() - start

        mwpm_wrong_mask = np.any(mwpm_pred != obs, axis=1)
        bposd_wrong_mask = np.any(bposd_pred != obs, axis=1)
        mwpm_errors = int(np.count_nonzero(mwpm_wrong_mask))
        bposd_errors = int(np.count_nonzero(bposd_wrong_mask))
        mwpm_only = int(np.count_nonzero(mwpm_wrong_mask & ~bposd_wrong_mask))
        bposd_only = int(np.count_nonzero(bposd_wrong_mask & ~mwpm_wrong_mask))
        discordant = mwpm_only + bposd_only
        p_raw = float(binomtest(bposd_only, discordant, 0.5, alternative="two-sided").pvalue) if discordant else 1.0
        p_values.append(p_raw)

        results.append({
            "cell_id": cid,
            "distance": d,
            "physical_error_rate": p,
            "shots_scored": n,
            "mwpm_errors": mwpm_errors,
            "mwpm_rate": mwpm_errors / n,
            "mwpm_wilson_95": wilson(mwpm_errors, n),
            "bposd_errors": bposd_errors,
            "bposd_rate": bposd_errors / n,
            "bposd_wilson_95": wilson(bposd_errors, n),
            "paired_mwpm_wrong_bposd_correct": mwpm_only,
            "paired_bposd_wrong_mwpm_correct": bposd_only,
            "paired_discordant_shots": discordant,
            "mcnemar_exact_p_raw": p_raw,
            "mwpm_decode_seconds": mwpm_seconds,
            "bposd_decode_seconds": bposd_seconds,
        })

    adjusted = holm_adjust(p_values)
    for item, p_adj in zip(results, adjusted):
        item["mcnemar_p_holm_adjusted"] = p_adj

    versions = {}
    for dist in ("numpy", "stim", "pymatching", "stimbposd", "ldpc", "sinter", "scipy"):
        try:
            versions[dist] = importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:
            versions[dist] = "MISSING"

    report = {
        "schema_version": "1.0",
        "validation_id": "QCORE-55-DECODER-COMPARISON-001",
        "status": "EXECUTED",
        "method": "paired holdout comparison: PyMatching MWPM vs STIMBPOSD BP+OSD",
        "holdout_resampling": False,
        "holdout_tuning": False,
        "same_shots_for_both_decoders": True,
        "shots_per_cell_requested": args.shots_per_cell,
        "decoder_parameters": {
            "mwpm": "PyMatching from Stim decomposed detector error model",
            "bposd": "STIMBPOSD BP+OSD",
            "max_bp_iters": args.max_bp_iters,
            "bp_method": "product_sum",
            "osd_order": args.osd_order,
            "osd_method": "osd_0",
        },
        "statistical_test": "exact paired McNemar/binomial test on discordant shots; Holm correction across matrix cells",
        "versions": versions,
        "python": platform.python_version(),
        "raw_sample_sha256": raw_input_hashes,
        "cells": results,
        "interpretation_guardrails": [
            "A lower observed error count is not by itself proof of decoder superiority.",
            "Paired tests are exploratory and apply only to these finite synthetic holdout samples.",
            "BP+OSD is a heuristic decoder, not an exact minimum-weight decoder.",
            "This experiment does not establish a fault-tolerance threshold, hardware performance, or quantum advantage.",
        ],
    }
    out = root / "decoder_method_comparison.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"REPORT_SHA256={sha256(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
