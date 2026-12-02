# v4.0 release notes

Introduces an independently implemented site-weighted MAP decoder for repetition memory, a uniform minimum-weight baseline, per-site calibration from synthetic labelled data, exact enumeration, deterministic blind holdout evaluation, tests, and a documented future Stim/PyMatching surface-code adapter path. No Willow raw data is included.


## v4.1 — Surface-Code Decoder Integration Adapter

- Added optional Stim rotated surface-code memory circuit builder.
- Added optional PyMatching DEM-to-MWPM benchmark runner.
- Added contract tests for parameter validation and dependency gating.
- Added separate requirements file and execution protocol.
- **Execution status: adapter implemented, external runtime integration pending.** Network DNS failure prevented installation of Stim/PyMatching in the build environment; no surface-code performance result is claimed.


## v4.2 — Weighted DEM bridge

- Added strict parser for a documented graphlike subset of flattened Stim DEM text.
- Converts mechanism probabilities to log-odds edge weights.
- Added optional PyMatching graph builder with boundary edges, fault IDs, and explicit independent-edge merging.
- Added parser and model-contract tests.
- Hyperedges, repeat/shift blocks, separator decompositions, and unsupported cases are rejected.
- Stim/PyMatching runtime remains pending because dependencies could not be installed in this build environment.


## v4.3 — Weighted DEM validation

- Added support for multiple logical-observable fault IDs on a single graphlike mechanism.
- Added deterministic mock-PyMatching tests verifying graph edge mapping, boundary mapping, fault-ID sets, and log-odds weights.
- Removed an unnecessary call not required by the documented edge-construction API.
- Confirmed strict parser rejection of unsupported DEM constructs remains in place.
- Real Stim/PyMatching runtime execution remains pending.


## v4.4 — Exact graph decoder cross-validation

- Added exhaustive subset-enumeration reference decoder for small graphlike DEMs.
- Added a separate syndrome-state dynamic-programming solver.
- Verified identical minimum-cost corrections and logical-observable parity for all 8 reachable syndromes in a five-mechanism synthetic graph.
- Added input validation, unreachable-syndrome checks, and a 24-mechanism exact-solver safety limit.
- No real PyMatching or Stim runtime execution is claimed.


## v4.5 — Surface-code benchmark harness

- Added optional Stim rotated-memory-X / PyMatching MWPM experiment runner.
- Added separate seeded calibration-diagnostic and blind-holdout sampler calls.
- Added holdout-only logical-error scoring and Wilson confidence intervals.
- Added machine-readable experiment metadata and explicit limitations.
- Added statistical tests independent of optional runtime dependencies.
- Optional surface-code experiment not executed in this environment; dependencies unavailable due DNS/network.


## v4.6 — Runtime qualification and evidence gate

- Added fail-closed optional dependency preflight for Stim, PyMatching, and NumPy.
- Added a machine-readable runtime report capturing Python/package versions and missing dependencies.
- Benchmark result schema now records software versions.
- Added tests preventing a dependency preflight from being misrepresented as benchmark execution.
- Build runtime reports Python 3.13.5 and NumPy 2.3.5; Stim and PyMatching are absent.
- Package installation was attempted and failed because package-index DNS resolution was unavailable. No benchmark was executed.


## v4.7 — Benchmark result audit

- Added JSON result audit for provenance, sample shapes, seeds, package versions, logical-error rate, and Wilson interval.
- Added exact paired McNemar analysis for matched per-shot decoder outcomes.
- Added tamper tests and input guards.
- Added explicit audit limitations: consistency checks do not independently reproduce the experiment.
- Stim/PyMatching runtime remains blocked; no surface-code benchmark executed.

\n\n## v4.8 — Independent Reproduction Runner & Evidence Capture

- Added a reproducibility runner that stores calibration and holdout detector/observable arrays as compressed NPZ.
- The holdout score is recomputed from the preserved arrays using the declared Stim circuit and PyMatching MWPM decoder.
- Added environment metadata, artifact SHA256/size manifest, and an independent directory audit command.
- Added fail-closed execution behavior and tests for artifact-integrity verification.
- 120 automated tests pass.
- Runtime gate remains blocked: Stim and PyMatching are absent; no surface-code benchmark was executed.
- The evidence workflow is not a second implementation or hardware reproduction.

\n\n## v4.9 — Independent Run Comparator

- Added strict comparison of two separately executed reproduction directories.
- Compares experiment configuration, seeds, software versions, audit status, holdout outcomes, and exact contents of four archived raw sample arrays.
- Emits a JSON comparison report and nonzero exit status on any discrepancy.
- Added synthetic tests for matching runs, raw-array divergence, seed mismatch, and failed audit.
- This is repeated execution of the same software stack, not an independent implementation or hardware reproduction.
- Stim/PyMatching remain unavailable in the build environment; no surface-code benchmark was executed.

\n\n## v5.0 — Single-Pass Evidence Runner

- Replaced the prior two-pass runner (benchmark execution followed by reseeding to preserve raw arrays) with a single canonical execution path.
- Calibration and holdout arrays are sampled once; the holdout arrays that are decoded and scored are exactly those written to the NPZ archive.
- Result metadata, audit, and artifact hashes are generated from that same execution.
- Parameter validation now occurs before optional dependency imports.
- Added fail-closed and early-validation tests.
- No actual surface-code run was possible because Stim and PyMatching remain unavailable in the build environment.

\n\n## v5.1 — Portable Container Execution Environment

- Added Dockerfile and exact package pins for NumPy 2.5.3, Stim 1.16.0, and PyMatching 2.4.0.
- Added build-time dependency import/version check.
- Added container smoke-run and audit instructions.
- Added GitHub Actions build, actual Stim/PyMatching smoke benchmark, and evidence audit workflow.
- Added tests for dependency pins, Docker configuration, CI smoke workflow, and image-digest caveat.
- This environment lacks Docker/Podman and Stim/PyMatching; container build and benchmark execution remain unverified here.

\n\n## v5.2 — Predeclared Surface-Code Benchmark Matrix

- Added full-factorial benchmark matrix across code distances 3, 5, 7 and physical error rates 0.001, 0.003, 0.005.
- Added deterministic, distinct calibration/holdout seeds for each cell.
- Added plan-only mode and explicit execution mode.
- Added per-cell result aggregation and fail-closed matrix status.
- Added tests for matrix structure, parameter validation, seed separation, holdout isolation, and dependency-blocked execution.
- No actual matrix cells executed in this environment because Stim/PyMatching and container runtimes remain unavailable.

\n\n## v5.3 — Evidence-Gated Benchmark Analysis

- Added complete-matrix-only analysis.
- Re-audits each cell and checks results against the predeclared experiment plan.
- Produces JSON, CSV, and Markdown research outputs with logical-error rates and Wilson intervals.
- Distance trends are descriptive and explicitly not threshold claims.
- Incomplete matrices, failed audits, and plan mismatches are rejected.
- Runtime remains blocked; no real benchmark data was generated in this environment.

\n\n## v5.4 — Remote Benchmark Execution Pipeline

- Merged the pinned Docker runtime specification into the v5.3 evidence-analysis release.
- Added a manually triggered/tag-triggered GitHub Actions workflow on a Docker-enabled runner.
- Workflow builds the container, executes the nine-cell Stim/PyMatching matrix, runs evidence-gated analysis, and uploads raw evidence and reports.
- Artifact upload runs even when earlier workflow stages fail, preserving partial logs and evidence.
- Added workflow structure, trigger, and command-order tests.
- Workflow has not yet been executed remotely; actual benchmark execution remains pending.
