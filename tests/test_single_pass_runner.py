import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qcore.reproduction import run_reproduction


class SinglePassRunnerTests(unittest.TestCase):
    def test_invalid_parameters_rejected_before_optional_imports(self):
        with self.assertRaisesRegex(ValueError, "distance must be odd"):
            run_reproduction(Path(tempfile.gettempdir())/"qcore_invalid", distance=4)

    def test_equal_seeds_rejected_before_optional_imports(self):
        with self.assertRaisesRegex(ValueError, "seeds must differ"):
            run_reproduction(Path(tempfile.gettempdir())/"qcore_invalid", calibration_seed=7, holdout_seed=7)

    def test_missing_stim_is_fail_closed(self):
        with patch.dict("sys.modules", {"stim": None, "pymatching": None}):
            with self.assertRaisesRegex(RuntimeError, "requires Stim and PyMatching"):
                run_reproduction(Path(tempfile.gettempdir())/"qcore_missing_deps")


if __name__ == "__main__":
    unittest.main()
