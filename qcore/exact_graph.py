"""Exact small-graph reference decoders for graphlike independent DEMs.

This module is a validation oracle for small detector graphs. It is not intended
for production-size surface codes: exhaustive enumeration is exponential.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import math

from .weighted_dem import ParsedDetectorErrorModel


@dataclass(frozen=True)
class GraphDecodeResult:
    syndrome: tuple[int, ...]
    correction: tuple[int, ...]
    observable_parity: tuple[int, ...]
    total_weight: float
    method: str


def _validate(parsed: ParsedDetectorErrorModel, syndrome):
    syn = tuple(int(x) for x in syndrome)
    if len(syn) != parsed.detector_count or any(x not in (0, 1) for x in syn):
        raise ValueError("syndrome must be binary and match detector_count")
    if len(parsed.mechanisms) > 24:
        raise ValueError("exact graph decoder limited to 24 mechanisms")
    return syn


def decode_exact_bruteforce(parsed: ParsedDetectorErrorModel, syndrome) -> GraphDecodeResult:
    """Enumerate all mechanism subsets and select minimum log-odds cost."""
    syn = _validate(parsed, syndrome)
    best = None
    m = len(parsed.mechanisms)
    for mask in range(1 << m):
        det = [0] * parsed.detector_count
        obs = [0] * parsed.observable_count
        weight = 0.0
        selected = []
        for i, mech in enumerate(parsed.mechanisms):
            if (mask >> i) & 1:
                selected.append(1)
                weight += mech.weight
                for d in mech.detectors:
                    det[d] ^= 1
                for l in mech.observables:
                    obs[l] ^= 1
            else:
                selected.append(0)
        if tuple(det) != syn:
            continue
        key = (weight, tuple(selected))
        if best is None or key < best[0]:
            best = (key, tuple(selected), tuple(obs))
    if best is None:
        raise ValueError("syndrome is not reachable by the supplied mechanisms")
    return GraphDecodeResult(syn, best[1], best[2], best[0][0], "exhaustive_subset")


def decode_exact_dynamic_programming(
    parsed: ParsedDetectorErrorModel, syndrome
) -> GraphDecodeResult:
    """Independent syndrome-state DP over mechanisms (min-cost path)."""
    syn = _validate(parsed, syndrome)
    # state -> (cost, correction bits, observable parity)
    zero = (0,) * parsed.detector_count
    states = {zero: (0.0, (), (0,) * parsed.observable_count)}
    for mech in parsed.mechanisms:
        updated = {}
        for state, (cost, bits, obs) in states.items():
            for take in (0, 1):
                nxt = list(state)
                nxt_obs = list(obs)
                if take:
                    for d in mech.detectors:
                        nxt[d] ^= 1
                    for l in mech.observables:
                        nxt_obs[l] ^= 1
                nxt = tuple(nxt)
                candidate = (cost + (mech.weight if take else 0.0),
                             bits + (take,), tuple(nxt_obs))
                previous = updated.get(nxt)
                if previous is None or (candidate[0], candidate[1]) < (previous[0], previous[1]):
                    updated[nxt] = candidate
        states = updated
    if syn not in states:
        raise ValueError("syndrome is not reachable by the supplied mechanisms")
    cost, bits, obs = states[syn]
    return GraphDecodeResult(syn, bits, obs, cost, "syndrome_dynamic_programming")


def all_reachable_syndromes(parsed: ParsedDetectorErrorModel):
    """Return all detector syndromes reachable by mechanism subsets."""
    syndromes = set()
    for choices in product((0, 1), repeat=len(parsed.mechanisms)):
        syn = [0] * parsed.detector_count
        for take, mech in zip(choices, parsed.mechanisms):
            if take:
                for d in mech.detectors:
                    syn[d] ^= 1
        syndromes.add(tuple(syn))
    return tuple(sorted(syndromes))
