"""Optional Stim + PyMatching surface-code integration.

This module deliberately imports optional dependencies lazily. It provides a
reproducible circuit-level MWPM baseline; it does NOT claim site-weighted
surface-code decoding. Weighted DEM construction is a separately gated task.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SurfaceCodeResult:
    code: str
    distance: int
    rounds: int
    shots: int
    detectors: int
    observables: int
    logical_errors: int
    logical_error_rate: float
    decoder: str = "PyMatching MWPM (Stim DEM)"


def build_rotated_memory_circuit(
    distance: int = 3,
    rounds: int | None = None,
    physical_error_rate: float = 0.003,
):
    """Build a Stim rotated-memory-X circuit with depolarizing circuit noise."""
    if distance < 3 or distance % 2 == 0:
        raise ValueError("distance must be an odd integer >= 3")
    if rounds is None:
        rounds = distance
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    if not 0.0 <= physical_error_rate < 0.5:
        raise ValueError("physical_error_rate must be in [0, 0.5)")
    try:
        import stim
    except ImportError as exc:
        raise RuntimeError(
            "Optional dependency missing: install qcore-surface extras "
            "with `pip install stim pymatching`."
        ) from exc
    return stim.Circuit.generated(
        "surface_code:rotated_memory_x",
        distance=distance,
        rounds=rounds,
        after_clifford_depolarization=physical_error_rate,
        before_round_data_depolarization=physical_error_rate,
        after_reset_flip_probability=physical_error_rate,
        before_measure_flip_probability=physical_error_rate,
    )


def run_surface_code_benchmark(
    distance: int = 3,
    rounds: int | None = None,
    physical_error_rate: float = 0.003,
    shots: int = 10_000,
    seed: int = 20261202,
) -> SurfaceCodeResult:
    """Run a deterministic-seed synthetic Stim/PyMatching benchmark."""
    if shots < 1:
        raise ValueError("shots must be >= 1")
    try:
        import numpy as np
        import pymatching
    except ImportError as exc:
        raise RuntimeError(
            "Optional dependencies missing: install `stim` and `pymatching`."
        ) from exc

    circuit = build_rotated_memory_circuit(distance, rounds, physical_error_rate)
    dem = circuit.detector_error_model(decompose_errors=True)
    matching = pymatching.Matching.from_detector_error_model(dem)
    sampler = circuit.compile_detector_sampler(seed=seed)
    syndrome, actual = sampler.sample(
        shots=shots, separate_observables=True
    )
    predicted = matching.decode_batch(syndrome)
    errors = int(np.sum(np.any(predicted != actual, axis=1)))
    n_obs = int(actual.shape[1])
    return SurfaceCodeResult(
        code="rotated_surface_code_memory_X",
        distance=distance,
        rounds=distance if rounds is None else rounds,
        shots=shots,
        detectors=int(syndrome.shape[1]),
        observables=n_obs,
        logical_errors=errors,
        logical_error_rate=errors / shots,
    )


def result_to_dict(result: SurfaceCodeResult) -> dict[str, Any]:
    from dataclasses import asdict
    return asdict(result)
