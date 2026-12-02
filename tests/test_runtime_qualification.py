import unittest
from unittest.mock import patch

from qcore.runtime_qualification import runtime_preflight


class RuntimeQualificationTests(unittest.TestCase):
    def test_preflight_has_fail_closed_status(self):
        result = runtime_preflight()
        self.assertIn(result["qualification"], ("READY", "BLOCKED_MISSING_DEPENDENCIES"))
        self.assertFalse(result["benchmark_executed"])
        self.assertIn("python_version", result)

    def test_missing_dependency_is_not_misreported_as_execution(self):
        with patch("qcore.runtime_qualification.importlib.import_module",
                   side_effect=ImportError("not installed")):
            result = runtime_preflight()
        self.assertEqual(result["qualification"], "BLOCKED_MISSING_DEPENDENCIES")
        self.assertEqual(set(result["missing_packages"]), {"stim", "pymatching", "numpy"})
        self.assertFalse(result["benchmark_executed"])


if __name__ == "__main__":
    unittest.main()
