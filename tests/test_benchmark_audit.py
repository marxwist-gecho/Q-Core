import unittest

from qcore.benchmark_audit import audit_benchmark_result, paired_mcnemar
from qcore.surface_code_benchmark import estimate_rate


def valid_result():
    est = estimate_rate(10, 1000, 0.95)
    return {
        "status": "EXECUTED",
        "experiment": "stim_rotated_memory_x_pymatching_mwpm",
        "software_versions": {"python":"3.13.5","stim":"1.15","pymatching":"2.2","numpy":"2.3.5"},
        "calibration": {"shots":100,"seed":11,"detectors_shape":[100,5],"observables_shape":[100,1]},
        "holdout": {"shots":1000,"seed":12,"detectors_shape":[1000,5],"observables_shape":[1000,1],
                    "errors":10,"logical_error_rate":est.rate,"confidence_level":0.95,
                    "wilson_interval":[est.interval_low,est.interval_high]},
        "provenance":{"sampling_calls_separate":True,"seeds_distinct":True,
                      "holdout_used_for_tuning":False,"hardware_data":False,
                      "raw_dataset_reproduction":False},
        "limitations":["simulated only"],
    }


class BenchmarkAuditTests(unittest.TestCase):
    def test_valid_fixture_passes(self):
        report = audit_benchmark_result(valid_result())
        self.assertEqual(report["audit_status"], "PASS")
        self.assertEqual(report["errors"], [])

    def test_rate_tampering_fails(self):
        result = valid_result()
        result["holdout"]["logical_error_rate"] = 0.5
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_wilson_tampering_fails(self):
        result = valid_result()
        result["holdout"]["wilson_interval"] = [0.0, 1.0]
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_equal_seeds_fail(self):
        result = valid_result()
        result["holdout"]["seed"] = result["calibration"]["seed"]
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_holdout_tuning_fails(self):
        result = valid_result()
        result["provenance"]["holdout_used_for_tuning"] = True
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_missing_software_version_fails(self):
        result = valid_result()
        del result["software_versions"]["stim"]
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_shape_mismatch_fails(self):
        result = valid_result()
        result["holdout"]["detectors_shape"] = [999, 5]
        self.assertEqual(audit_benchmark_result(result)["audit_status"], "FAIL")

    def test_paired_mcnemar_exact(self):
        result = paired_mcnemar([1,1,0,0,1], [0,0,0,1,1])
        self.assertEqual(result["baseline_only_failures"], 2)
        self.assertEqual(result["candidate_only_failures"], 1)
        self.assertAlmostEqual(result["exact_two_sided_mcnemar_p"], 1.0)

    def test_paired_mcnemar_detects_directional_difference(self):
        result = paired_mcnemar([1]*10 + [0]*10, [0]*10 + [0]*10)
        self.assertEqual(result["baseline_only_failures"], 10)
        self.assertEqual(result["candidate_only_failures"], 0)
        self.assertAlmostEqual(result["exact_two_sided_mcnemar_p"], 2/1024)

    def test_paired_mcnemar_rejects_unmatched_inputs(self):
        with self.assertRaises(ValueError):
            paired_mcnemar([0,1], [0])

    def test_paired_mcnemar_rejects_nonbinary(self):
        with self.assertRaises(ValueError):
            paired_mcnemar([0,2], [0,1])


if __name__ == "__main__":
    unittest.main()
