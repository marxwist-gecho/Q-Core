import tempfile
import unittest
from pathlib import Path

from qcore.benchmark_matrix import build_matrix, run_matrix


class BenchmarkMatrixTests(unittest.TestCase):
    def test_default_matrix_has_nine_cells(self):
        plan = build_matrix()
        self.assertEqual(len(plan["cells"]), 9)
        self.assertEqual(plan["design"], "full_factorial_distance_by_physical_error_rate")

    def test_seeds_are_unique_and_split(self):
        cells = build_matrix()["cells"]
        seeds = []
        for c in cells:
            self.assertNotEqual(c["calibration_seed"], c["holdout_seed"])
            seeds.extend([c["calibration_seed"], c["holdout_seed"]])
        self.assertEqual(len(seeds), len(set(seeds)))

    def test_invalid_even_distance_rejected(self):
        with self.assertRaisesRegex(ValueError, "odd integers"):
            build_matrix(distances=[3, 4])

    def test_duplicate_rates_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            build_matrix(physical_error_rates=[0.001, 0.001])

    def test_invalid_rate_rejected(self):
        with self.assertRaisesRegex(ValueError, "in \[0, 0.5\)"):
            build_matrix(physical_error_rates=[0.6])

    def test_plan_marks_holdout_not_for_tuning(self):
        self.assertFalse(build_matrix()["holdout_used_for_tuning"])

    def test_runtime_block_is_not_reported_as_pass(self):
        plan = build_matrix(distances=[3], physical_error_rates=[0.003])
        with tempfile.TemporaryDirectory() as td:
            summary = run_matrix(plan, Path(td)/"out")
            self.assertEqual(summary["matrix_status"], "INCOMPLETE_OR_FAILED")
            self.assertEqual(summary["completed_cells"], 0)
            self.assertEqual(summary["cell_results"][0]["status"], "BLOCKED_OR_FAILED")


if __name__ == "__main__":
    unittest.main()
