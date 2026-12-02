import json
import tempfile
import unittest
from pathlib import Path

from qcore.reproduction import sha256_file, audit_reproduction_dir, environment_record


class ReproductionTests(unittest.TestCase):
    def test_sha256_is_stable(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.bin"
            p.write_bytes(b"qcore")
            self.assertEqual(sha256_file(p), sha256_file(p))

    def test_environment_has_required_fields(self):
        env = environment_record()
        for key in ("python", "stim", "pymatching", "numpy", "qcore"):
            self.assertIn(key, env)

    def test_artifact_manifest_tamper_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "benchmark_result.json").write_text(json.dumps({
                "status": "NOT_EXECUTED"
            }))
            (root / "artifact.bin").write_bytes(b"original")
            import hashlib
            manifest = {"artifact.bin": {
                "sha256": hashlib.sha256(b"original").hexdigest(),
                "bytes": 8
            }}
            (root / "ARTIFACT_MANIFEST.json").write_text(json.dumps(manifest))
            report = audit_reproduction_dir(root)
            self.assertEqual(report["audit_status"], "FAIL")
            (root / "artifact.bin").write_bytes(b"tampered")
            report = audit_reproduction_dir(root)
            self.assertIn("SHA256 mismatch: artifact.bin", report["artifact_hash_errors"])


if __name__ == "__main__":
    unittest.main()
