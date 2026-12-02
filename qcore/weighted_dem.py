"""Strict parser and weighted graph adapter for flattened Stim DEM text.

Only graphlike mechanisms are accepted: one or two detector targets and any number of logical-observable targets. Repeat/shift instructions and hyperedges are
rejected rather than silently misinterpreted.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class DetectorMechanism:
    probability: float
    detectors: tuple[int, ...]
    observables: tuple[int, ...]
    weight: float
    source_line: int


@dataclass(frozen=True)
class ParsedDetectorErrorModel:
    mechanisms: tuple[DetectorMechanism, ...]
    detector_count: int
    observable_count: int


def parse_flattened_dem(text: str) -> ParsedDetectorErrorModel:
    if not isinstance(text, str):
        raise TypeError("DEM input must be text")
    mechanisms = []
    max_d = max_l = -1
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith(("repeat", "shift_detectors")):
            raise ValueError(f"line {line_no}: DEM must be flattened; unsupported instruction")
        if re.match(r"^(detector|logical_observable)(?:\s|\()", low):
            # Metadata declarations are accepted but not needed to build edges.
            targets = re.findall(r"\b([DL])(\\d+)\b", line, flags=re.I)
            for kind, idx in targets:
                if kind.upper() == "D":
                    max_d = max(max_d, int(idx))
                else:
                    max_l = max(max_l, int(idx))
            continue
        m = re.fullmatch(r"error\(([^()]*)\)\s+(.+)", line, flags=re.I)
        if not m:
            raise ValueError(f"line {line_no}: unsupported or malformed DEM instruction")
        try:
            probability = float(m.group(1))
        except ValueError as exc:
            raise ValueError(f"line {line_no}: invalid probability") from exc
        if not 0.0 < probability < 0.5:
            raise ValueError(f"line {line_no}: probability must be in (0, 0.5)")
        target_text = m.group(2).strip()
        if "^" in target_text:
            raise ValueError(f"line {line_no}: decomposed separator syntax not supported by strict v4.2 parser")
        tokens = target_text.split()
        detectors, observables = [], []
        for token in tokens:
            mt = re.fullmatch(r"D(\d+)", token, flags=re.I)
            ml = re.fullmatch(r"L(\d+)", token, flags=re.I)
            if mt:
                detectors.append(int(mt.group(1)))
            elif ml:
                observables.append(int(ml.group(1)))
            else:
                raise ValueError(f"line {line_no}: invalid target {token!r}")
        if len(set(detectors)) != len(detectors) or len(set(observables)) != len(observables):
            raise ValueError(f"line {line_no}: duplicate target")
        if len(detectors) not in (1, 2):
            raise ValueError(f"line {line_no}: graphlike mechanisms require one or two detectors")
        max_d = max(max_d, *detectors)
        if observables: max_l = max(max_l, *observables)
        mechanisms.append(DetectorMechanism(
            probability=probability,
            detectors=tuple(detectors),
            observables=tuple(observables),
            weight=math.log((1.0-probability)/probability),
            source_line=line_no,
        ))
    if not mechanisms:
        raise ValueError("DEM contains no supported error mechanisms")
    return ParsedDetectorErrorModel(tuple(mechanisms), max_d+1, max_l+1)


def to_pymatching(parsed: ParsedDetectorErrorModel):
    """Build a PyMatching graph using explicit DEM-derived log-odds weights."""
    try:
        import pymatching
    except ImportError as exc:
        raise RuntimeError("Install optional dependency `pymatching` to build decoder graph") from exc
    matching = pymatching.Matching()
    for mech in parsed.mechanisms:
        fault_ids = set(mech.observables)
        if len(mech.detectors) == 1:
            matching.add_boundary_edge(
                mech.detectors[0], fault_ids=fault_ids or None,
                weight=mech.weight, error_probability=mech.probability,
                merge_strategy="independent",
            )
        else:
            matching.add_edge(
                mech.detectors[0], mech.detectors[1],
                fault_ids=fault_ids or None, weight=mech.weight,
                error_probability=mech.probability,
                merge_strategy="independent",
            )
    return matching
