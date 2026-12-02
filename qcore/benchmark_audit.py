"""Independent audit of Q-CORE surface-code benchmark JSON outputs."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def _wilson(errors: int, shots: int, confidence_level: float):
    zmap = {
        0.90: 1.6448536269514722,
        0.95: 1.959963984540054,
        0.99: 2.5758293035489004,
    }
    if confidence_level not in zmap:
        raise ValueError("unsupported confidence level")
    z = zmap[confidence_level]
    p = errors / shots
    den = 1 + z*z/shots
    centre = (p + z*z/(2*shots)) / den
    half = z * math.sqrt(p*(1-p)/shots + z*z/(4*shots*shots)) / den
    lo = 0.0 if errors == 0 else max(0.0, centre-half)
    hi = 1.0 if errors == shots else min(1.0, centre+half)
    return lo, hi


def audit_benchmark_result(result: dict[str, Any]) -> dict[str, Any]:
    """Validate consistency and provenance; never upgrades missing evidence."""
    errors = []
    warnings = []
    if result.get("status") != "EXECUTED":
        errors.append("result status is not EXECUTED")
    if result.get("experiment") != "stim_rotated_memory_x_pymatching_mwpm":
        errors.append("unexpected experiment identifier")
    calibration = result.get("calibration") or {}
    holdout = result.get("holdout") or {}
    provenance = result.get("provenance") or {}
    versions = result.get("software_versions") or {}

    cshots = calibration.get("shots")
    hshots = holdout.get("shots")
    if not isinstance(cshots, int) or cshots < 1:
        errors.append("invalid calibration shot count")
    if not isinstance(hshots, int) or hshots < 1:
        errors.append("invalid holdout shot count")
    if calibration.get("seed") == holdout.get("seed"):
        errors.append("calibration and holdout seeds are not distinct")
    if provenance.get("sampling_calls_separate") is not True:
        errors.append("separate sampler calls not attested")
    if provenance.get("seeds_distinct") is not True:
        errors.append("distinct seeds not attested")
    if provenance.get("holdout_used_for_tuning") is not False:
        errors.append("holdout tuning exclusion not attested")
    if provenance.get("hardware_data") is not False:
        errors.append("hardware provenance is missing or ambiguous")
    if provenance.get("raw_dataset_reproduction") is not False:
        errors.append("raw dataset provenance is missing or ambiguous")

    for key in ("python", "stim", "pymatching", "numpy"):
        if not isinstance(versions.get(key), str) or not versions.get(key):
            errors.append(f"missing software version: {key}")

    err_count = holdout.get("errors")
    rate = holdout.get("logical_error_rate")
    level = holdout.get("confidence_level")
    interval = holdout.get("wilson_interval")
    if isinstance(hshots, int) and hshots > 0 and isinstance(err_count, int):
        if not 0 <= err_count <= hshots:
            errors.append("holdout error count outside valid range")
        else:
            expected_rate = err_count / hshots
            if not isinstance(rate, (int, float)) or not math.isclose(rate, expected_rate, rel_tol=0, abs_tol=1e-12):
                errors.append("reported holdout rate does not match errors/shots")
            try:
                lo, hi = _wilson(err_count, hshots, level)
                if (not isinstance(interval, list) or len(interval) != 2 or
                    not math.isclose(interval[0], lo, rel_tol=0, abs_tol=1e-10) or
                    not math.isclose(interval[1], hi, rel_tol=0, abs_tol=1e-10)):
                    errors.append("reported Wilson interval does not match independent recomputation")
            except (ValueError, TypeError):
                errors.append("invalid confidence level or interval")
    else:
        errors.append("missing or invalid holdout error count")

    for sample_name, sample in (("calibration", calibration), ("holdout", holdout)):
        ds = sample.get("detectors_shape")
        obs = sample.get("observables_shape")
        n = sample.get("shots")
        if not (isinstance(ds, list) and len(ds) == 2 and ds[0] == n and isinstance(ds[1], int) and ds[1] > 0):
            errors.append(f"{sample_name} detector array shape inconsistent with shots")
        if not (isinstance(obs, list) and len(obs) == 2 and obs[0] == n and isinstance(obs[1], int) and obs[1] > 0):
            errors.append(f"{sample_name} observable array shape inconsistent with shots")

    if result.get("limitations") is None:
        warnings.append("limitations section absent")
    return {
        "audit_status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "checks": {
            "independent_seeds": not any("seeds" in e for e in errors),
            "holdout_not_used_for_tuning": provenance.get("holdout_used_for_tuning") is False,
            "rate_recomputed": not any("rate does not match" in e for e in errors),
            "wilson_interval_recomputed": not any("Wilson interval" in e for e in errors),
            "software_versions_present": all(versions.get(k) for k in ("python","stim","pymatching","numpy")),
        },
        "interpretation": "Audit checks internal consistency and declared provenance only; it does not independently reproduce the simulation.",
    }


def audit_file(path: str | Path) -> dict[str, Any]:
    result = json.loads(Path(path).read_text())
    return audit_benchmark_result(result)


def paired_mcnemar(baseline_failures, candidate_failures) -> dict[str, Any]:
    """Exact two-sided McNemar test from matched per-shot binary outcomes."""
    a = tuple(int(x) for x in baseline_failures)
    b = tuple(int(x) for x in candidate_failures)
    if len(a) == 0 or len(a) != len(b):
        raise ValueError("matched non-empty arrays of equal length are required")
    if any(x not in (0, 1) for x in a+b):
        raise ValueError("outcomes must be binary 0/1")
    baseline_only = sum(x == 1 and y == 0 for x, y in zip(a,b))
    candidate_only = sum(x == 0 and y == 1 for x, y in zip(a,b))
    discordant = baseline_only + candidate_only
    if discordant == 0:
        p_value = 1.0
    else:
        k = min(baseline_only, candidate_only)
        tail = sum(math.comb(discordant, i) for i in range(k+1)) / (2**discordant)
        p_value = min(1.0, 2*tail)
    return {
        "shots": len(a),
        "baseline_errors": sum(a),
        "candidate_errors": sum(b),
        "baseline_only_failures": baseline_only,
        "candidate_only_failures": candidate_only,
        "discordant_pairs": discordant,
        "exact_two_sided_mcnemar_p": p_value,
        "method": "exact_binomial_test_on_discordant_matched_pairs",
        "warning": "Requires both decoders evaluated on exactly the same per-shot cases; aggregate counts alone are insufficient.",
    }
