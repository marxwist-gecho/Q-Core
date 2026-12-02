import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from qcore.independent_compare import compare_run_directories


def make_run(root: Path, mutate=False):
    root.mkdir()
    arrays = {
        "calibration_detectors": np.array([[0, 1], [1, 0]], dtype=np.uint8),
        "calibration_observables": np.array([[0], [1]], dtype=np.uint8),
        "holdout_detectors": np.array([[1, 1], [0, 0]], dtype=np.uint8),
        "holdout_observables": np.array([[1], [0]], dtype=np.uint8),
    }
    if mutate:
        arrays["holdout_detectors"][0, 0] = 0
    np.savez_compressed(root / "raw_samples.npz", **arrays)
    result = {
        "experiment": "stim_rotated_memory_x_pymatching_mwpm",
        "status": "EXECUTED", "code": "rotated_surface_code_memory_X",
        "distance": 3, "rounds": 3, "physical_error_rate": 0.003,
        "decoder": "PyMatching MWPM from Stim DEM",
        "software_versions": {"python":"3.13.5","stim":"1.15","pymatching":"2.2","numpy":"2.3.5"},
        "calibration": {"shots":2,"seed":11},
        "holdout": {"shots":2,"seed":12,"errors":1,"logical_error_rate":0.5,
                    "wilson_interval":[0.09453120573423074,0.9054687942657693]},
        "raw_samples":{"file":"raw_samples.npz","sha256":"synthetic-fixture"},
    }
    (root / "benchmark_result.json").write_text(json.dumps(result))
    (root / "independent_audit.json").write_text(json.dumps({"audit_status":"PASS"}))


class IndependentCompareTests(unittest.TestCase):
    def test_identical_run_directories_pass(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/"a", Path(td)/"b"
            make_run(a); make_run(b)
            report = compare_run_directories(a, b)
            self.assertEqual(report["comparison_status"], "PASS")
            self.assertTrue(all(v["exact_match"] for v in report["array_comparisons"].values()))

    def test_changed_raw_array_fails(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/"a", Path(td)/"b"
            make_run(a); make_run(b, mutate=True)
            report = compare_run_directories(a, b)
            self.assertEqual(report["comparison_status"], "FAIL")
            self.assertIn("raw sample array differs: holdout_detectors", report["errors"])

    def test_changed_seed_fails(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/"a", Path(td)/"b"
            make_run(a); make_run(b)
            p=b/"benchmark_result.json"
            result=json.loads(p.read_text()); result["holdout"]["seed"]=99
            p.write_text(json.dumps(result))
            report=compare_run_directories(a,b)
            self.assertIn("holdout parameter differs: seed", report["errors"])

    def test_failed_audit_fails(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/"a", Path(td)/"b"
            make_run(a); make_run(b)
            (b/"independent_audit.json").write_text(json.dumps({"audit_status":"FAIL"}))
            report=compare_run_directories(a,b)
            self.assertIn("run B benchmark audit did not PASS", report["errors"])


if __name__ == "__main__":
    unittest.main()
