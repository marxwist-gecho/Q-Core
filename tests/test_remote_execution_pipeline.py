import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RemoteExecutionPipelineTests(unittest.TestCase):
    def test_container_and_lockfile_are_present(self):
        self.assertTrue((ROOT / "Dockerfile").is_file())
        self.assertTrue((ROOT / "requirements-surface-code.lock").is_file())
        lock = (ROOT / "requirements-surface-code.lock").read_text()
        self.assertIn("stim==1.16.0", lock)
        self.assertIn("pymatching==2.4.0", lock)
        self.assertIn("numpy==2.5.3", lock)

    def test_workflow_builds_runs_analyzes_and_uploads(self):
        workflow = (ROOT / ".github/workflows/qcore-remote-execution.yml").read_text()
        for fragment in (
            "docker build", "run_benchmark_matrix.py --run",
            "analyze_benchmark_matrix.py", "actions/upload-artifact@v4",
            "if: always()", "retention-days: 90",
        ):
            self.assertIn(fragment, workflow)

    def test_manual_trigger_and_tag_trigger(self):
        workflow = (ROOT / ".github/workflows/qcore-remote-execution.yml").read_text()
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("qcore-v5.4*", workflow)

    def test_evidence_script_runs_matrix_then_analysis(self):
        script = (ROOT / "scripts/run_remote_matrix.sh").read_text()
        self.assertLess(script.index("run_benchmark_matrix.py"), script.index("analyze_benchmark_matrix.py"))

    def test_workflow_uses_entrypoint_override_for_matrix_cli(self):
        workflow = (ROOT / ".github/workflows/qcore-remote-execution.yml").read_text()
        self.assertIn("--entrypoint python", workflow)


if __name__ == "__main__":
    unittest.main()
