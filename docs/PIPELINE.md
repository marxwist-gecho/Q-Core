# End-to-End Benchmark Laboratory v3.5

## Workflow
1. Discover dataset in `research/public_dataset_registry.json`.
2. Download it manually from its publisher and inspect its licence and README.
3. Preserve the original file unchanged in a controlled import directory.
4. Create metadata using `imports/metadata_template.json`; identify the exact value column and metric semantics.
5. Run `python -m qcore.ingest import source.csv metadata.json normalized.json`.
6. Inspect normalized records and source SHA-256; normalization does not authenticate source or prove scientific validity.
7. Human reviewer verifies source, methods, task, device, postselection, decoder, noise model and raw observations.
8. Compare only records matching task, QEC mode, postselection, metric, unit, protocol, noise model and decoder.
9. Publish a report with source digest, code version, environment, exclusions and reviewer decision.

## Supported inputs
CSV, JSON arrays/objects with a `records` list, JSONL/NDJSON. ZIP/HDF5/Parquet require format-specific extraction/adapter work; do not treat them as parsed by this release.

## Fail-closed rules
- Imports always retain `IMPORTED_UNVERIFIED`; ingestion never upgrades evidence status.
- Unsupported metrics and unit mismatches are rejected.
- Probability-like values must be in [0,1].
- Comparisons are grouped by full protocol signature.
- Hashes establish file identity/integrity only, not provenance, correctness, or independent replication.
- Reports are descriptive, not a universal ranking.

## MCOIN
Decision for the bundled demo: `HOLD_SYNTHETIC_FIXTURE_ONLY`. No real dataset is bundled or independently qualified.
