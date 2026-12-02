import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qcore.matrix_analysis import analyze_matrix


class MatrixAnalysisTests(unittest.TestCase):
    def _plan(self):
        return {"cells":[{"cell_id":"d3_p0.003","distance":3,"physical_error_rate":0.003,
                          "calibration_seed":10,"holdout_seed":11}]}

    def test_incomplete_matrix_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"matrix_plan.json").write_text(json.dumps(self._plan()))
            (root/"matrix_summary.json").write_text(json.dumps({
                "matrix_status":"INCOMPLETE_OR_FAILED","cell_results":[]
            }))
            with self.assertRaisesRegex(ValueError,"cell count"):
                analyze_matrix(root)

    def test_non_pass_matrix_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"matrix_plan.json").write_text(json.dumps(self._plan()))
            (root/"matrix_summary.json").write_text(json.dumps({
                "matrix_status":"INCOMPLETE_OR_FAILED","cell_results":[{"cell_id":"d3_p0.003"}]
            }))
            with self.assertRaisesRegex(ValueError,"not PASS"):
                analyze_matrix(root)

    def test_missing_matrix_files_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(FileNotFoundError):
                analyze_matrix(td)


if __name__ == "__main__":
    unittest.main()
