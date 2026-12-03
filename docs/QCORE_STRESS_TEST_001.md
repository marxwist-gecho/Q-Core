# Q-CORE STRESS TEST 001 — Execution Protocol

## Purpose
Exercise the existing Q-CORE 5.8 implementation using deterministic analysis checks and real Stim/PyMatching sampling/decoding cells.

This is an executable engineering stress harness. It is not the full 5.8 threshold-estimation experiment and does not establish an asymptotic threshold.

## Files
- `scripts/qcore58_stress_test.py`
- `.github/workflows/qcore58_stress_test.yml`

## Default run
- Distances: 3, 5, 7
- Bases: X and Z
- Physical error probabilities: 0, 0.003, 0.01
- Shots per cell: 5,000
- Cells: 18
- Total shots: 90,000

## Checks
1. Deterministic seed derivation.
2. Wilson interval boundary conditions.
3. Crossing detection: no crossing, one crossing, exact grid crossing, multiple crossings and grid edge.
4. Actual Stim circuit generation and sampling.
5. Actual PyMatching decoding.
6. Shot-count, logical-error-rate and confidence-interval invariants.
7. JSON/CSV/failure-register output and SHA-256 manifest generation.

## Run locally inside the repository
```bash
python scripts/qcore58_stress_test.py \
  --output output/qcore58_stress \
  --shots 5000 \
  --batch-size 1000 \
  --distances 3,5,7 \
  --physical-rates 0,0.003,0.01
```

## Run through GitHub Actions
1. Open Actions.
2. Select `Q-CORE Stress Test 001`.
3. Select `Run workflow`.
4. Keep defaults for the initial run.
5. Download artifact `qcore-stress-test-001-<run_id>` after completion.

## Outputs
- `QCORE_STRESS_TEST_REPORT.json`
- `QCORE_STRESS_TEST_RESULTS.csv`
- `QCORE_STRESS_TEST_FAILURE_REGISTER.json`
- `QCORE_STRESS_TEST_MANIFEST.json`
- Runner environment record.

## Acceptance
A run is an engineering PASS only if all analysis checks and all configured sampling/decoder cells pass, expected cells are complete, and the evidence manifest verifies.

A failed or incomplete run must remain a failure. Do not treat artifact upload as scientific acceptance.

## Limitations
- The current harness does not measure peak RAM or detailed CPU utilization.
- It does not test distributed execution or hardware quantum processors.
- The crossing test fixtures validate the current crossing function's edge behaviour; they do not prove the correctness of all scientific estimators.
- A successful stress run is not independent scientific validation.
