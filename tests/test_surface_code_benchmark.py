import unittest

from qcore.surface_code_benchmark import wilson_interval, estimate_rate


class SurfaceCodeBenchmarkStatsTests(unittest.TestCase):
    def test_wilson_interval_contains_point_estimate(self):
        lo, hi = wilson_interval(10, 1000)
        self.assertLessEqual(lo, 0.01)
        self.assertGreaterEqual(hi, 0.01)

    def test_zero_errors_has_nonzero_upper_bound(self):
        lo, hi = wilson_interval(0, 1000)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.0)

    def test_all_errors_has_upper_bound_one(self):
        lo, hi = wilson_interval(100, 100)
        self.assertLess(lo, 1.0)
        self.assertEqual(hi, 1.0)

    def test_rejects_invalid_counts(self):
        for errors, shots in ((0, 0), (-1, 10), (11, 10)):
            with self.assertRaises(ValueError):
                wilson_interval(errors, shots)

    def test_rejects_invalid_confidence_level(self):
        with self.assertRaises(ValueError):
            wilson_interval(1, 10, 0.975)

    def test_estimate_rate_structure(self):
        r = estimate_rate(7, 1000)
        self.assertEqual(r.errors, 7)
        self.assertEqual(r.shots, 1000)
        self.assertEqual(r.rate, 0.007)
        self.assertLess(r.interval_low, r.rate)
        self.assertGreater(r.interval_high, r.rate)


if __name__ == "__main__":
    unittest.main()
