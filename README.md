# MARX MCOIN Q-CORE 001 — v5.4
## Remote Benchmark Execution Pipeline

### Objective
Remove dependence on the restricted local build environment by providing a remote, Docker-enabled CI execution path that can build the pinned runtime, execute the predeclared nine-cell Stim/PyMatching benchmark, analyze only a complete audited matrix, and retain the evidence as a downloadable workflow artifact.

### Included
- Merged Docker runtime and exact scientific package lockfile from the v5.1 environment specification.
- GitHub Actions workflow triggered manually (`workflow_dispatch`) or by a `qcore-v5.4*` tag.
- Remote Docker image build.
- Actual nine-cell benchmark execution using the v5.2 matrix.
- Evidence-gated analysis using the v5.3 analysis engine.
- Artifact upload configured to run even if build, execution, or analysis fails.
- Runner environment metadata capture.
- Tests for workflow structure and execution ordering.

### Run remotely
1. Place this repository in a GitHub repository.
2. Ensure GitHub Actions is enabled.
3. Push the v5.4 package.
4. Open Actions → Q-CORE remote benchmark execution → Run workflow.

Alternatively, create and push a tag beginning with `qcore-v5.4`.

The workflow builds the container, executes the nine cells, analyzes only if the matrix summary passes, and uploads the output directory as a workflow artifact. If a stage fails, the workflow still attempts to upload available logs and partial evidence.

### Expected evidence
- Runner environment record.
- `matrix_plan.json` and `matrix_summary.json`.
- Per-cell `raw_samples.npz`.
- Per-cell benchmark result, audit, and artifact manifest.
- If all cells pass: `matrix_analysis.json`, `matrix_results.csv`, and `matrix_analysis.md`.

### Current status
The workflow definition is implemented and structurally tested. It has not been run on GitHub Actions from this environment; no GitHub repository or remote execution permission was supplied. Therefore no real surface-code benchmark has yet been executed by this release.

### Scientific limits
A successful workflow would demonstrate a reproducible Stim circuit-level simulation and evidence pipeline. It would not by itself establish hardware performance, independent implementation correctness, a fault-tolerance threshold, quantum advantage, Willow reproduction, or AlphaQubit superiority.

### Tests
`python -m unittest discover -s tests -v`
