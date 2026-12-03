# Q-CORE 5.8 — Threshold Convergence & Finite-Size Scaling

## Objective

Test whether the adjacent-distance crossing drift observed in Q-CORE 5.7 stabilizes as code distance increases. This is a finite-size study; it does not claim a universal or hardware threshold.

## Fixed experimental design

- Code family: Stim rotated surface-code memory circuits.
- Decoder: PyMatching minimum-weight perfect matching (MWPM).
- Noise model: same circuit-level depolarizing parameterization used in Q-CORE 5.6 and 5.7.
- Bases: X-memory and Z-memory.
- Code distances: 7, 9, 11, 13, 15, 17, 19, 21.
- Physical error grid: 0.55% through 0.95%, in 0.05 percentage-point increments.
- Default sampling: 50,000 shots per cell.
- Uncertainty: 2,000 parametric binomial bootstrap replicates per adjacent-distance pair.
- Seeds: deterministically derived from the experiment seed, phase, basis, distance and physical error rate.

The full matrix contains 8 distances × 2 bases × 9 physical error rates = 144 cells, or 7.2 million shots at the default setting.

## Analysis plan

1. Estimate logical error rates for each distance, basis and physical error rate.
2. Retain every observed adjacent-distance crossing within the tested grid.
3. Estimate crossing uncertainty by resampling each cell's logical-error count using a binomial model.
4. Fit two descriptive finite-size forms to crossing versus mean inverse distance:
   - p_c(d) = p_inf + a/d
   - p_c(d) = p_inf + a/d²
5. Report fit residuals, crossing counts and bootstrap intervals.
6. Treat fitted p_inf values as model-dependent extrapolations only. Do not select a model solely because it has the lower RMSE.
7. Flag missing crossings, low bootstrap support and grid-edge sensitivity for follow-up.

## Interpretation limits

Bootstrap intervals represent sampling uncertainty conditional on the circuit model, decoder, tested grid and estimator. They do not capture model misspecification, hardware effects or systematic decoder limitations.

A finite-size extrapolation is not by itself proof of an asymptotic threshold. No hardware validation, quantum advantage, universal threshold or decoder superiority is claimed.

## Reproduction

The workflow is manually dispatched from GitHub Actions. The default run uses 50,000 shots per cell and 2,000 bootstrap replicates. The output includes:

- `qcore58_finite_size_report.json`
- `qcore58_results.csv`
- `QCORE58_MANIFEST.json`

The manifest records SHA-256 hashes and byte sizes for the report and CSV.
