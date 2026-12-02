"""Reproducible surface-code benchmark harness with isolated shot sets.

The optional Stim/PyMatching runtime is required to execute this module.
Calibration and holdout shots are sampled in separate calls with distinct seeds.
The holdout is the only set used for the reported logical-error estimate.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any


@dataclass(frozen=True)
class RateEstimate:
    errors: int
    shots: int
    rate: float
    confidence_level: float
    interval_low: float
    interval_high: float


def wilson_interval(errors: int, shots: int, confidence_level: float = 0.95):
    if shots <= 0 or errors < 0 or errors > shots:
        raise ValueError("require shots > 0 and 0 <= errors <= shots")
    if not 0.0 < confidence_level < 1.0:
        raise ValueError("confidence_level must be in (0, 1)")
    # z values for common confidence levels; avoid mandatory scipy dependency.
    z_by_level = {0.90: 1.6448536269514722, 0.95: 1.959963984540054, 0.99: 2.5758293035489004}
    if confidence_level not in z_by_level:
        raise ValueError("supported confidence levels: 0.90, 0.95, 0.99")
    z = z_by_level[confidence_level]
    p = errors / shots
    denom = 1.0 + z*z/shots
    centre = (p + z*z/(2*shots)) / denom
    half = z * math.sqrt((p*(1-p)/shots) + z*z/(4*shots*shots)) / denom
    low = 0.0 if errors == 0 else max(0.0, centre-half)
    high = 1.0 if errors == shots else min(1.0, centre+half)
    return low, high


def estimate_rate(errors: int, shots: int, confidence_level: float = 0.95) -> RateEstimate:
    lo, hi = wilson_interval(errors, shots, confidence_level)
    return RateEstimate(errors, shots, errors/shots, confidence_level, lo, hi)


def _require_optional():
    try:
        import numpy as np
        import stim
        import pymatching
    except ImportError as exc:
        raise RuntimeError(
            "Benchmark requires optional packages. Install with "
            "`pip install -r requirements-surface-code.txt`."
        ) from exc
    return np, stim, pymatching


def run_isolated_surface_code_benchmark(
    distance: int = 3,
    rounds: int | None = None,
    physical_error_rate: float = 0.003,
    calibration_shots: int = 2_000,
    holdout_shots: int = 10_000,
    calibration_seed: int = 20261203,
    holdout_seed: int = 20261204,
    confidence_level: float = 0.95,
) -> dict[str, Any]:
    """Run separate calibration and blind holdout sampling.

    The conventional MWPM model is specified from the known simulator noise
    parameters, not fitted on calibration shots. Calibration shots are retained
    as a separate diagnostic sample; no holdout-derived tuning is performed.
    """
    if distance < 3 or distance % 2 == 0:
        raise ValueError("distance must be odd and >= 3")
    if rounds is None:
        rounds = distance
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    if not 0 <= physical_error_rate < 0.5:
        raise ValueError("physical_error_rate must be in [0, 0.5)")
    if calibration_shots < 1 or holdout_shots < 1:
        raise ValueError("calibration_shots and holdout_shots must be >= 1")
    if calibration_seed == holdout_seed:
        raise ValueError("calibration and holdout seeds must differ")

    np, stim, pymatching = _require_optional()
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

    sampler_cal = circuit.compile_detector_sampler(seed=calibration_seed)
    cal_det, cal_obs = sampler_cal.sample(
        shots=calibration_shots, separate_observables=True
    )
    sampler_hold = circuit.compile_detector_sampler(seed=holdout_seed)
    hold_det, hold_obs = sampler_hold.sample(
        shots=holdout_shots, separate_observables=True
    )
    predictions = matching.decode_batch(hold_det)
    wrong = int(np.sum(np.any(predictions != hold_obs, axis=1)))
    rate = estimate_rate(wrong, holdout_shots, confidence_level)

    return {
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
    }
