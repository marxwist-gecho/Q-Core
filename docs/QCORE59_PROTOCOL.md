# Q-CORE 5.9 — Robustness & Independent Statistical Audit

## Objective
Regenerate the Q-CORE 5.8 finite-size matrix and independently audit raw results, focusing on multiple crossings, bootstrap support, physical-error-grid sensitivity, and finite-size model sensitivity.

## Execution
- Rebuilds the repository Docker runtime.
- Re-runs the Stim rotated surface-code memory matrix.
- Uses 8 distances (7–21), X/Z bases, 9 physical error rates (0.55%–0.95%), and 50,000 shots per cell by default.
- Runs a separate analysis implementation against the generated CSV.
- Default independent bootstrap: 2,000 replicates.

## Independent audit checks
1. Verify source manifest hashes and byte sizes.
2. Verify complete 144-cell matrix, uniqueness, shot totals, logical-error counts/rates, and independently recomputed Wilson intervals.
3. Recompute adjacent-distance crossings with a separate root-finding implementation, including exact-zero plateaus.
4. Retain all roots rather than silently selecting only the lowest crossing.
5. Bootstrap support separately for each observed root.
6. Flag grid-edge roots and report leave-one-grid-rate-out sensitivity.
7. Compare descriptive 1/d and 1/d² fits using lowest-root, median-root, and all-root strategies.
8. Generate a SHA-256 manifest for audit outputs.

## Outputs
- output/qcore58/qcore58_finite_size_report.json
- output/qcore58/qcore58_results.csv
- output/qcore59_audit/QCORE59_INDEPENDENT_AUDIT.json
- output/qcore59_audit/QCORE59_AUDIT_SUMMARY.json
- output/qcore59_audit/QCORE59_AUDIT_MANIFEST.json

## Acceptance
Engineering PASS requires source manifest integrity, exact matrix coverage, no duplicate cells, valid counts/rates, Wilson interval agreement, and crossing-count/location agreement with the source report.

PASS means the independent analysis pipeline and consistency checks completed. It does not validate the underlying scientific model or independently reproduce the circuit simulator and decoder.

## Interpretation limits
The fresh matrix uses the same Stim/PyMatching stack and circuit model. The audit is independent at the analysis-code level, not an independent simulator or decoder implementation. Bootstrap intervals remain conditional on the noise model and observed counts. Finite-size extrapolations remain descriptive. No hardware validation, universal threshold, quantum advantage, or decoder superiority is claimed.
