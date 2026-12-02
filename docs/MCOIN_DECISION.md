# MCOIN Decision — v4.0

Decision: `REPETITION_CODE_PROTOTYPE_VALIDATED_SURFACE_CODE_PENDING`

Validated:
- Independent weighted MAP repetition decoder implemented.
- Uniform minimum-weight baseline implemented.
- Per-site priors estimated from labelled synthetic calibration shots.
- Deterministic blind holdout simulation and exact enumeration cross-check implemented.
- Automated tests and archive integrity checks pass.

Not validated:
- Surface-code decoder.
- Willow raw-data reproduction.
- Any comparison against AlphaQubit 2 or other published decoder using matched raw shots.
- Quantum hardware performance or deployment.

Decision Firewall: no extrapolation from repetition-code results to surface-code or Willow performance.


## v4.1 decision update

**Decision:** `SURFACE_CODE_ADAPTER_IMPLEMENTED_RUNTIME_PENDING`.

The code now contains an optional Stim/PyMatching integration path and contract tests. Since the required packages could not be installed in this build environment, no surface-code simulation or decoder benchmark was executed. The v4.0 repetition-code validation remains the only executed decoder-performance evidence. Weighted surface-code decoding remains pending.


## v4.2 decision update

**Decision:** `WEIGHTED_DEM_BRIDGE_IMPLEMENTED_STATIC_TESTS_PASSED_RUNTIME_PENDING`.

The strict flattened graphlike DEM parser and PyMatching graph-construction adapter are implemented. The parser derives per-mechanism log-odds weights and rejects unsupported hyperedges, repeat/shift blocks, and decomposition separators. Static unit tests can validate the parser and weight calculations without optional packages. Runtime graph construction and surface-code benchmark remain pending Stim/PyMatching installation and execution.


## v4.3 decision update

**Decision:** `WEIGHTED_DEM_ADAPTER_CONTRACT_VALIDATED_REAL_RUNTIME_PENDING`.

The parser and adapter pass deterministic contract tests, including mocked verification of detector edges, boundary edges, multiple logical-observable fault IDs, and probability-derived weights. This validates the adapter's expected calls and data mapping, not the behavior of an installed PyMatching runtime. Stim circuit generation and real PyMatching decoding remain unexecuted.


## v4.4 decision update

**Decision:** `EXACT_SMALL_GRAPH_CROSS_VALIDATION_PASSED_SURFACE_RUNTIME_PENDING`.

Two independent small-graph algorithms (exhaustive subset enumeration and syndrome-state dynamic programming) agree on minimum-cost corrections, observable parity, and objective cost for all 8 reachable syndromes in the included five-mechanism fixture. This establishes internal exact-oracle consistency on that fixture. It does not validate the real PyMatching package, Stim circuit generation, a surface-code decoder, or hardware performance.


## v4.5 decision update

**Decision:** `SURFACE_CODE_BENCHMARK_HARNESS_IMPLEMENTED_RUNTIME_PENDING`.

The reproducible experiment harness is implemented with independent calibration-diagnostic and holdout sampling calls, distinct seeds, holdout-only scoring, and Wilson confidence intervals. The calibration shots are not used to fit the fixed-model MWPM decoder. The optional Stim/PyMatching experiment was not executed in this build environment. This release adds protocol and code, not surface-code performance evidence.


## v4.6 decision update

**Decision:** `RUNTIME_QUALIFICATION_BLOCKED_DEPENDENCIES_MISSING`.

The fail-closed preflight was executed. Python 3.13.5 and NumPy 2.3.5 are present; Stim and PyMatching are missing. A package installation attempt failed due package-index DNS resolution. The preflight correctly reports `BLOCKED_MISSING_DEPENDENCIES`. No surface-code benchmark was run and no performance evidence is added in this release.


## v4.7 decision update

**Decision:** `BENCHMARK_RESULT_AUDIT_IMPLEMENTED_TESTS_PASSED_RUNTIME_BLOCKED`.

The independent result-audit layer and paired per-shot comparison test are implemented and covered by automated tests. The audit validates report consistency and declared provenance but cannot independently recreate the simulation. Stim and PyMatching remain missing in this environment, so no executed surface-code result exists to audit.

\n\n## v4.8 decision update

**Decision:** `REPRODUCTION_RUNNER_IMPLEMENTED_TESTS_PASSED_RUNTIME_BLOCKED`.

Validated:
- Evidence-capture runner and artifact audit implemented.
- Raw sample archive format, metadata, hash ledger, and fail-closed dependency behavior covered by tests.
- 120 automated tests pass.

Not validated:
- Actual Stim/PyMatching surface-code execution in this environment.
- Independent reproduction by a second implementation or research group.
- Quantum hardware results, hardware qualification, quantum advantage, Willow reproduction, or AlphaQubit comparison.

Next gate: execute v4.8 in a network-enabled or pre-provisioned environment with recorded Stim/PyMatching versions; preserve raw arrays; pass the artifact and benchmark audits; then arrange an independent second-runner reproduction.

\n\n## v4.9 decision update

**Decision:** `INDEPENDENT_RUN_COMPARATOR_IMPLEMENTED_SYNTHETIC_TESTS_PASSED_RUNTIME_BLOCKED`.

Validated:
- Two-run comparison pipeline implemented.
- Exact raw-array equality and parameter/version/seed/result checks covered by synthetic tests.
- Fail-closed comparison behavior covered by tests.

Not validated:
- Actual Stim/PyMatching repeated surface-code runs.
- Independent second implementation or second research-group reproduction.
- Quantum hardware performance or qualification, quantum advantage, Willow reproduction, or AlphaQubit comparison.

Next gate: execute two clean runs in a provisioned environment; require both benchmark audits and the two-run comparator to PASS before describing the simulator experiment as repeatable.

\n\n## v5.0 decision update

**Decision:** `SINGLE_PASS_EVIDENCE_RUNNER_IMPLEMENTED_TESTS_PASSED_RUNTIME_BLOCKED`.

Validated:
- The runner now samples calibration and holdout arrays once each.
- The scored holdout arrays are exactly the arrays persisted in the NPZ artifact.
- Result, audit, and artifact manifest are created from the same execution.
- Early input validation and fail-closed missing-dependency behavior are covered by tests.

Not validated:
- Actual Stim/PyMatching surface-code execution in this environment.
- Independent second implementation or second research-group reproduction.
- Quantum hardware performance, quantum advantage, Willow reproduction, or AlphaQubit head-to-head performance.

Next gate: execute the single-pass runner in a provisioned environment and require the per-run audit and two-run comparator to pass.

\n\n## v5.1 decision update

**Decision:** `PORTABLE_CONTAINER_ENVIRONMENT_SPECIFIED_CI_QUALIFICATION_PENDING`.

Implemented:
- Container build specification with exact scientific package versions.
- Build-time runtime import check.
- CI workflow for container build, actual Stim/PyMatching smoke execution, and evidence audit.
- Deployment and qualification instructions.

Not validated in this environment:
- Docker image build.
- Successful Stim/PyMatching import inside the image.
- Actual surface-code smoke benchmark.
- Scientific correctness, hardware performance, independent implementation reproduction, or quantum advantage.

The current environment has neither Docker/Podman nor Stim/PyMatching. The CI workflow must pass on a Docker-enabled runner before this milestone can be called runtime-qualified.

\n\n## v5.2 decision update

**Decision:** `PREDECLARED_BENCHMARK_MATRIX_IMPLEMENTED_PLAN_VALIDATED_RUNTIME_BLOCKED`.

Implemented:
- Nine-cell distance/noise experiment design.
- Predeclared seeds and separate calibration/holdout samples.
- Plan-only generation and explicit execution mode.
- Per-cell evidence capture and fail-closed summary aggregation.

Validated:
- Automated tests cover plan structure, parameter constraints, seed uniqueness, holdout separation, and blocked runtime handling.

Not validated:
- Any actual Stim/PyMatching matrix cell.
- Surface-code logical-error measurements from an executed run.
- Multi-decoder comparison, independent implementation reproduction, quantum hardware performance, or quantum advantage.

Next gate: execute all nine cells in the v5.1 provisioned container and retain every raw sample and audit artifact.

\n\n## v5.3 decision update

**Decision:** `EVIDENCE_GATED_MATRIX_ANALYSIS_IMPLEMENTED_TESTS_PASSED_BENCHMARK_RUNTIME_BLOCKED`.

Implemented:
- Analysis of complete nine-cell benchmark matrices.
- Per-cell audit and predeclared-plan consistency checks.
- Machine-readable JSON/CSV and human-readable Markdown outputs.
- Fail-closed handling for incomplete or failed matrices.

Not validated:
- Actual surface-code benchmark data.
- A logical-error scaling trend or threshold.
- Decoder superiority, hardware performance, independent implementation reproduction, or quantum advantage.

Next gate: execute the full matrix in a qualified Stim/PyMatching environment, then run the evidence-gated analysis against those real artifacts.

\n\n## v5.4 decision update

**Decision:** `REMOTE_EXECUTION_PIPELINE_IMPLEMENTED_STRUCTURAL_TESTS_PASSED_REMOTE_RUN_PENDING`.

Implemented:
- Docker runtime and pinned scientific dependency lockfile merged with the matrix and evidence-analysis release.
- GitHub Actions remote execution workflow.
- Full matrix execution followed by evidence-gated analysis.
- Artifact upload even on failure, with runner environment metadata.
- Workflow configuration tests.

Not validated:
- Remote workflow execution.
- Docker image build on a hosted runner.
- Any actual Stim/PyMatching matrix cell.
- Logical-error scaling, fault-tolerance threshold, independent replication, quantum hardware performance, or quantum advantage.

Next gate: run the workflow in a GitHub repository and inspect its uploaded artifact. This requires repository access and a GitHub Actions run; the current chat environment cannot trigger the user's repository workflow.
