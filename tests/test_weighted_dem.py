import math
import unittest

from qcore.weighted_dem import parse_flattened_dem


class WeightedDemTests(unittest.TestCase):
    def test_parses_pair_and_boundary_edges(self):
        dem = parse_flattened_dem("""
            error(0.1) D0 D1
            error(0.2) D1 L0
        """)
        self.assertEqual(dem.detector_count, 2)
        self.assertEqual(dem.observable_count, 1)
        self.assertEqual(len(dem.mechanisms), 2)
        self.assertAlmostEqual(dem.mechanisms[0].weight, math.log(9))
        self.assertEqual(dem.mechanisms[1].detectors, (1,))
        self.assertEqual(dem.mechanisms[1].observables, (0,))

    def test_comments_and_metadata(self):
        dem = parse_flattened_dem("""
            detector(0, 0) D0
            logical_observable L0
            error(0.05) D0 L0 # mechanism
        """)
        self.assertEqual((dem.detector_count, dem.observable_count), (1, 1))

    def test_rejects_hyperedge(self):
        with self.assertRaisesRegex(ValueError, "graphlike"):
            parse_flattened_dem("error(0.1) D0 D1 D2")

    def test_rejects_zero_detector_mechanism(self):
        with self.assertRaises(ValueError):
            parse_flattened_dem("error(0.1) L0")

    def test_rejects_repeat_and_shift(self):
        for text in ("repeat 2 {", "shift_detectors 1"):
            with self.assertRaisesRegex(ValueError, "flattened"):
                parse_flattened_dem(text)

    def test_rejects_separator(self):
        with self.assertRaisesRegex(ValueError, "separator"):
            parse_flattened_dem("error(0.1) D0 ^ D1")

    def test_rejects_bad_probability(self):
        for p in ("0", "0.5", "-0.1", "1.2"):
            with self.assertRaises(ValueError):
                parse_flattened_dem(f"error({p}) D0")

    def test_accepts_multiple_observable_fault_ids(self):
        dem = parse_flattened_dem("error(0.1) D0 L0 L1")
        self.assertEqual(dem.mechanisms[0].observables, (0, 1))
        self.assertEqual(dem.observable_count, 2)


    def test_pymatching_builder_maps_weight_and_fault_ids(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import patch

        calls = []
        class FakeMatching:
            def add_edge(self, *args, **kwargs):
                calls.append(("edge", args, kwargs))
            def add_boundary_edge(self, *args, **kwargs):
                calls.append(("boundary", args, kwargs))
        fake_module = SimpleNamespace(Matching=FakeMatching)
        with patch.dict(sys.modules, {"pymatching": fake_module}):
            from qcore.weighted_dem import to_pymatching
            dem = parse_flattened_dem(
                "error(0.1) D0 D1 L0 L1\nerror(0.2) D1 L0"
            )
            to_pymatching(dem)

        self.assertEqual(calls[0][0], "edge")
        self.assertEqual(calls[0][1], (0, 1))
        self.assertEqual(calls[0][2]["fault_ids"], {0, 1})
        self.assertAlmostEqual(calls[0][2]["weight"], math.log(9))
        self.assertEqual(calls[1][0], "boundary")
        self.assertEqual(calls[1][1], (1,))
        self.assertEqual(calls[1][2]["fault_ids"], {0})
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
