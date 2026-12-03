#!/usr/bin/env python3
"""Q-CORE 5.8: finite-size crossing drift and convergence study."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import time
from pathlib import Path

import numpy as np
import stim
import pymatching

DISTANCES = [7, 9, 11, 13, 15, 17, 19, 21]
BASES = {
    "X": "surface_code:rotated_memory_x",
    "Z": "surface_code:rotated_memory_z",
}
PGRID = [0.0055, 0.0060, 0.0065, 0.0070, 0.0075,
         0.0080, 0.0085, 0.0090, 0.0095]


def seed_for(base: int, phase: str, basis: str, distance: int, p: float) -> int:
    raw = f"{base}|{phase}|{basis}|{distance}|{p:.7f}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:4], "big") & 0x7fffffff


def wilson_interval(errors: int, shots: int) -> list[float]:
    z = 1.959963984540054
    phat = errors / shots
    den = 1 + z * z / shots
    center = (phat + z * z / (2 * shots)) / den
    half = z * math.sqrt(
        phat * (1 - phat) / shots + z * z / (4 * shots * shots)
    ) / den
    return [max(0.0, center - half), min(1.0, center + half)]


def sample_cell(basis: str, distance: int, p: float,
                shots: int, batch_size: int, seed: int) -> dict:
    circuit = stim.Circuit.generated(
        BASES[basis],
        distance=distance,
        rounds=distance,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        after_reset_flip_probability=p,
        before_measure_flip_probability=p,
    )
    dem = circuit.detector_error_model(decompose_errors=True)
    decoder = pymatching.Matching.from_detector_error_model(dem)
    sampler = circuit.compile_detector_sampler(seed=seed)

    errors = 0
    completed = 0
    sampling_seconds = 0.0
    decoding_seconds = 0.0

    while completed < shots:
        count = min(batch_size, shots - completed)
        started = time.perf_counter()
        detectors, observables = sampler.sample(
            shots=count, separate_observables=True
        )
        sampling_seconds += time.perf_counter() - started

        started = time.perf_counter()
        predictions = decoder.decode_batch(detectors)
        decoding_seconds += time.perf_counter() - started

        errors += int(np.count_nonzero(
            np.any(predictions != observables, axis=1)
        ))
        completed += count

    return {
        "basis": basis,
        "distance": distance,
        "physical_error_rate": p,
        "shots": completed,
        "logical_errors": errors,
        "logical_error_rate": errors / completed,
        "wilson_95": wilson_interval(errors, completed),
        "seed": seed,
        "detector_count": circuit.num_detectors,
        "observable_count": circuit.num_observables,
        "dem_sha256": hashlib.sha256(str(dem).encode()).hexdigest(),
        "sampling_seconds": sampling_seconds,
        "decoding_seconds": decoding_seconds,
    }


def find_crossings(physical_rates: list[float],
                   lower_distance_rates: list[float],
                   higher_distance_rates: list[float]) -> list[float]:
    """Linear interpolation of all sign changes in the tested physical-rate grid."""
    differences = (
        np.asarray(higher_distance_rates, dtype=float)
        - np.asarray(lower_distance_rates, dtype=float)
    )
    found = []
    for index in range(len(physical_rates) - 1):
        left = float(differences[index])
        right = float(differences[index + 1])
        if left == 0:
            found.append(float(physical_rates[index]))
        elif left * right < 0:
            p0 = physical_rates[index]
            p1 = physical_rates[index + 1]
            found.append(float(p0 + (-left) * (p1 - p0) / (right - left)))
    if differences[-1] == 0:
        found.append(float(physical_rates[-1]))
    return sorted(set(found))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Q-CORE 5.8 finite-size crossing and convergence study"
    )
    parser.add_argument("--output", default="/output/qcore58")
    parser.add_argument("--shots", type=int, default=50000)
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261208)
    args = parser.parse_args()

    if min(args.shots, args.batch_size, args.bootstrap) < 1:
        parser.error("shots, batch-size and bootstrap must all be positive")

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    started_all = time.perf_counter()

    rows = []
    for basis in BASES:
        for physical_rate in PGRID:
            for distance in DISTANCES:
                seed = seed_for(
                    args.seed, "finite-size", basis, distance, physical_rate
                )
                print(
                    f"START {basis} d={distance} p={physical_rate:.4f} "
                    f"shots={args.shots}",
                    flush=True,
                )
                result = sample_cell(
                    basis, distance, physical_rate,
                    args.shots, args.batch_size, seed
                )
                rows.append(result)
                print(
                    f"DONE {basis} d={distance} p={physical_rate:.4f} "
                    f"errors={result['logical_errors']}",
                    flush=True,
                )

    pair_results = []
    extrapolations = []
    rng = np.random.default_rng(args.seed + 1)

    for basis in BASES:
        by_distance = {
            distance: [
                next(
                    row for row in rows
                    if row["basis"] == basis
                    and row["distance"] == distance
                    and row["physical_error_rate"] == physical_rate
                )
                for physical_rate in PGRID
            ]
            for distance in DISTANCES
        }

        crossing_points = []
        for lower_distance, higher_distance in zip(
            DISTANCES, DISTANCES[1:]
        ):
            lower_rows = by_distance[lower_distance]
            higher_rows = by_distance[higher_distance]
            observed = find_crossings(
                PGRID,
                [row["logical_error_rate"] for row in lower_rows],
                [row["logical_error_rate"] for row in higher_rows],
            )

            bootstrap_values = []
            if observed:
                for _ in range(args.bootstrap):
                    lower_boot = [
                        rng.binomial(row["shots"], row["logical_error_rate"])
                        / row["shots"]
                        for row in lower_rows
                    ]
                    higher_boot = [
                        rng.binomial(row["shots"], row["logical_error_rate"])
                        / row["shots"]
                        for row in higher_rows
                    ]
                    boot_crossings = find_crossings(
                        PGRID, lower_boot, higher_boot
                    )
                    if boot_crossings:
                        bootstrap_values.append(
                            min(boot_crossings,
                                key=lambda value: abs(value - observed[0]))
                        )

            if bootstrap_values:
                q025, median, q975 = np.quantile(
                    bootstrap_values, [0.025, 0.5, 0.975]
                ).tolist()
                ci95 = [float(q025), float(q975)]
            else:
                median = None
                ci95 = [None, None]

            item = {
                "basis": basis,
                "distance_pair": [lower_distance, higher_distance],
                "observed_crossings": observed,
                "primary_crossing": observed[0] if observed else None,
                "bootstrap_valid": len(bootstrap_values),
                "bootstrap_fraction": len(bootstrap_values) / args.bootstrap,
                "bootstrap_ci95": ci95,
                "bootstrap_median": median,
            }
            pair_results.append(item)

            if observed:
                mean_distance = (lower_distance + higher_distance) / 2.0
                crossing_points.append((1.0 / mean_distance, observed[0]))

        # Two descriptive finite-size forms are compared, not treated as truth.
        for power in (1, 2):
            if len(crossing_points) >= 3:
                x = np.asarray([point[0] ** power for point in crossing_points])
                y = np.asarray([point[1] for point in crossing_points])
                slope, intercept = np.polyfit(x, y, 1)
                predicted = intercept + slope * x
                rmse = float(np.sqrt(np.mean((y - predicted) ** 2)))
                extrapolations.append({
                    "basis": basis,
                    "model": f"p_inf + a/d^{power}",
                    "p_infinity": float(intercept),
                    "finite_size_coefficient": float(slope),
                    "rmse": rmse,
                    "crossing_points": len(crossing_points),
                    "status": "DESCRIPTIVE_FIT_ONLY",
                })
            else:
                extrapolations.append({
                    "basis": basis,
                    "model": f"p_inf + a/d^{power}",
                    "status": "INSUFFICIENT_CROSSINGS",
                    "crossing_points": len(crossing_points),
                })

    report = {
        "schema_version": "1.0",
        "experiment_id": "QCORE-58-FINITE-SIZE-SCALING-001",
        "status": "EXECUTED",
        "code_family": "Stim rotated surface-code memory",
        "decoder": "PyMatching MWPM",
        "noise_model": (
            "Circuit-level depolarizing model; equal p for after-Clifford "
            "depolarization, before-round data depolarization, reset flips "
            "and measurement flips."
        ),
        "distances": DISTANCES,
        "bases": list(BASES),
        "physical_error_grid": PGRID,
        "shots_per_cell": args.shots,
        "bootstrap_replicates_per_pair": args.bootstrap,
        "adjacent_distance_crossings": pair_results,
        "finite_size_extrapolations": extrapolations,
        "software": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "stim": stim.__version__,
            "pymatching": pymatching.__version__,
        },
        "total_wall_seconds": time.perf_counter() - started_all,
        "interpretation_limits": [
            "Extrapolations are descriptive finite-size models, not proof of an asymptotic threshold.",
            "Results apply only to this code family, noise model, decoder and logical-error metric.",
            "Bootstrap intervals quantify sampling uncertainty, not model or hardware uncertainty.",
            "Grid truncation and multiple crossings can affect crossing selection; all observed crossings are retained.",
            "No hardware validation, universal threshold or quantum advantage is claimed.",
        ],
    }

    report_path = output / "qcore58_finite_size_report.json"
    csv_path = output / "qcore58_results.csv"
    manifest_path = output / "QCORE58_MANIFEST.json"

    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    columns = [
        "basis", "distance", "physical_error_rate", "shots",
        "logical_errors", "logical_error_rate", "wilson_95", "seed",
        "detector_count", "observable_count", "dem_sha256",
        "sampling_seconds", "decoding_seconds",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row[column] for column in columns})

    manifest = {}
    for path in (report_path, csv_path):
        manifest[path.name] = {
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "status": "EXECUTED",
        "cells": len(rows),
        "shots_total": len(rows) * args.shots,
        "crossings_found": sum(
            item["primary_crossing"] is not None for item in pair_results
        ),
        "wall_seconds": report["total_wall_seconds"],
    }, indent=2))


if __name__ == "__main__":
    main()
