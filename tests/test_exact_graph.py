import unittest

from qcore.weighted_dem import parse_flattened_dem
from qcore.exact_graph import (
    decode_exact_bruteforce,
    decode_exact_dynamic_programming,
    all_reachable_syndromes,
)


class ExactGraphCrossValidationTests(unittest.TestCase):
    def setUp(self):
        self.dem = parse_flattened_dem("""
            error(0.10) D0 D1 L0
            error(0.20) D1 D2
            error(0.07) D0 L1
            error(0.15) D2 L0 L1
            error(0.03) D1
        """)

    def test_bruteforce_and_dp_match_all_reachable_syndromes(self):
        syndromes = all_reachable_syndromes(self.dem)
        self.assertGreater(len(syndromes), 1)
        for syndrome in syndromes:
            a = decode_exact_bruteforce(self.dem, syndrome)
            b = decode_exact_dynamic_programming(self.dem, syndrome)
            self.assertEqual(a.correction, b.correction)
            self.assertEqual(a.observable_parity, b.observable_parity)
            self.assertAlmostEqual(a.total_weight, b.total_weight, places=12)

    def test_zero_syndrome_selects_empty_correction(self):
        result = decode_exact_bruteforce(self.dem, (0, 0, 0))
        self.assertEqual(result.correction, (0, 0, 0, 0, 0))
        self.assertEqual(result.observable_parity, (0, 0))

    def test_known_single_mechanism_syndrome(self):
        result = decode_exact_bruteforce(self.dem, (1, 0, 0))
        self.assertEqual(result.correction, (0, 0, 1, 0, 0))
        self.assertEqual(result.observable_parity, (0, 1))

    def test_invalid_syndrome_rejected(self):
        for syndrome in ((0, 1), (0, 1, 2), (0, 0, 0, 0)):
            with self.assertRaises(ValueError):
                decode_exact_bruteforce(self.dem, syndrome)

    def test_unreachable_syndrome_rejected(self):
        dem = parse_flattened_dem("error(0.1) D0 D1")
        with self.assertRaisesRegex(ValueError, "not reachable"):
            decode_exact_bruteforce(dem, (1, 0))

    def test_mechanism_limit_enforced(self):
        dem = parse_flattened_dem("\n".join(
            f"error(0.1) D0" for _ in range(25)
        ))
        with self.assertRaisesRegex(ValueError, "24 mechanisms"):
            decode_exact_bruteforce(dem, (0,))


if __name__ == "__main__":
    unittest.main()
