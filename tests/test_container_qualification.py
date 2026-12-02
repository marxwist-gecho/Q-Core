import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ContainerQualificationTests(unittest.TestCase):
    def test_exact_scientific_dependency_pins(self):
        lines = (ROOT / "requirements-surface-code.lock").read_text().splitlines()
        self.assertIn("numpy==2.5.3", lines)
        self.assertIn("stim==1.16.0", lines)
        self.assertIn("pymatching==2.4.0", lines)

    def test_dockerfile_installs_lockfile(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertIn("FROM python:3.13-slim", dockerfile)
        self.assertIn("requirements-surface-code.lock", dockerfile)
        self.assertIn("pip install", dockerfile)

    def test_ci_runs_real_container_smoke(self):
        workflow = (ROOT / ".github/workflows/qcore-container.yml").read_text()
        self.assertIn("docker build", workflow)
        self.assertIn("docker run", workflow)
        self.assertIn("--holdout-shots 500", workflow)
        self.assertIn("audit_reproduction.py", workflow)

    def test_deployment_warns_about_base_image_digest(self):
        readme = (ROOT / "deployment/README.md").read_text()
        self.assertIn("not digest-pinned", readme)
        self.assertIn("scientific correctness", readme)


if __name__ == "__main__":
    unittest.main()
