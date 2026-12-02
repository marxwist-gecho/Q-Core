import unittest

from qcore.surface_code_adapter import (
    build_rotated_memory_circuit,
    run_surface_code_benchmark,
)


class SurfaceCodeAdapterContractTests(unittest.TestCase):
    def test_rejects_even_distance(self):
        with self.assertRaises(ValueError):
            build_rotated_memory_circuit(distance=4)

    def test_rejects_distance_below_three(self):
        with self.assertRaises(ValueError):
            build_rotated_memory_circuit(distance=1)

    def test_rejects_invalid_rounds(self):
        with self.assertRaises(ValueError):
            build_rotated_memory_circuit(distance=3, rounds=0)

    def test_rejects_invalid_probability(self):
        with self.assertRaises(ValueError):
            build_rotated_memory_circuit(distance=3, physical_error_rate=0.5)

    def test_rejects_zero_shots(self):
        with self.assertRaises(ValueError):
            run_surface_code_benchmark(shots=0)

    def test_optional_dependency_gate_is_clear(self):
        try:
            import stim
            import pymatching
        except ImportError:
            with self.assertRaisesRegex(RuntimeError, "Optional dependency"):
                build_rotated_memory_circuit(distance=3)
        else:
            circuit = build_rotated_memory_circuit(distance=3, rounds=3)
            self.assertGreater(circuit.num_detectors, 0)


if __name__ == "__main__":
    unittest.main()
