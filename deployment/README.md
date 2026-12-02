# Q-CORE v5.1 Container Deployment

## Pinned runtime
- Python base: official `python:3.13-slim` image tag.
- NumPy: 2.5.3
- Stim: 1.16.0
- PyMatching: 2.4.0

Package versions are pinned exactly. The Python base image tag is not digest-pinned; for a production or regulated deployment, resolve and record the immutable image digest before use.

## Build
From the repository root:
```bash
docker build -t marx-mcoin-qcore:5.1 .
```

## Execute a small smoke benchmark
```bash
mkdir -p output
docker run --rm -v "$PWD/output:/output" marx-mcoin-qcore:5.1 \
  --output /output/smoke --distance 3 --rounds 3 --p 0.003 \
  --calibration-shots 100 --holdout-shots 500 \
  --calibration-seed 20261203 --holdout-seed 20261204
```

## Audit and compare
The runner writes `benchmark_result.json`, `raw_samples.npz`, `independent_audit.json`, and `ARTIFACT_MANIFEST.json`.
```bash
docker run --rm --entrypoint python marx-mcoin-qcore:5.1 audit_reproduction.py /output/smoke
```
For two separate executions, mount two output directories and use `compare_reproductions.py` after copying them to a host with Python and NumPy installed.

## Research run
After the smoke test passes, run the predeclared research parameters, increasing shot counts and code distances only after confirming resource requirements. Record the full command, image digest, package versions, host architecture, and output hashes.

## Limits
A successful container build only qualifies packaging and dependency installation. A successful smoke benchmark validates that the runtime path executes. Neither establishes scientific correctness, hardware performance, independent implementation reproduction, or quantum advantage.
