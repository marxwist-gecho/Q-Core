# v4.0 Independent Decoder Laboratory

## Objective
Develop and test an independently implemented decoder before access to Willow raw shots is available. The first implementation is deliberately limited to an odd-length repetition memory under independent, site-dependent bit-flip noise.

## Decoder
For a syndrome of an n-bit repetition code, there are two complementary error chains. The weighted MAP decoder scores both using per-site Bernoulli error probabilities estimated from a labelled synthetic calibration set with Jeffreys smoothing. The baseline selects the minimum-Hamming-weight chain (uniform prior).

## Evaluation
- Seven data bits, six parity checks.
- 50,000 synthetic calibration shots with site-dependent injected error rates.
- Per-site error probabilities estimated from calibration observations.
- 100,000 independent blind holdout shots generated from the same declared synthetic profile.
- Exact enumeration over all 2^7 error patterns used as a matched-prior theoretical cross-check.
- Tests verify syndrome consistency, exact matched-prior optimality, calibration reproducibility and input validation.

## Critical limitation
This is not a surface-code decoder, not a Shor-code decoder, not a Willow data decoder, and not a quantum-hardware experiment. It demonstrates a reusable weighted-decoding method on a small classical code only. It does not establish improved performance on Google's data or against AlphaQubit 2.

## Surface-code route
The documented next adapter should use Stim to construct a circuit and detector error model, then PyMatching's `Matching.from_detector_error_model` and `decode_batch` API. PyMatching supports matching-based decoding when error mechanisms are graphlike; hypergraph/correlated mechanisms require additional care. The exact circuit, noise model and observables must match the benchmark before comparisons.
