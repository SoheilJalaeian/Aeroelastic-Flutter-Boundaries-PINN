import json
import math
import unittest

import numpy as np

from measurements import read_experiment
from physics import bending_check, reduced_frequency, span_integrals
from pilot import ROOT, check_boundaries


class CantileverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["stage0"]
        cls.wing, _ = read_experiment(cfg["raw_sha256"])
        cls.length = cls.wing["span_m"]
        cls.terms = span_integrals(cls.length, cfg["quadrature_order"])

    def test_clamped_root_free_tip_and_normalization(self):
        check_boundaries(self.length)

    def test_dimensionless_integrals(self):
        b, h, t, j, p = self.terms
        length = self.length
        np.testing.assert_allclose(
            [b / length, h / length, t / length, j * length**3, p * length],
            [104/405, 37/105, 8/15, 16/5, 4/3], atol=0, rtol=1e-13,
        )

    def test_bending_solution_and_rayleigh_upper_bound(self):
        result = bending_check(self.length, self.wing["EI_Nm2"],
                               self.wing["mass_kg_per_m"], self.terms)
        self.assertAlmostEqual(result["first_dimensionless_root"], 1.875104, places=6)
        # Independent calculation in original inch, second and pound-force units.
        expected = 1.875104**2 * math.sqrt(1.407e5 / 1.877e-4) / (2 * math.pi * 48**2)
        self.assertAlmostEqual(result["analytical_Hz"], expected, places=5)
        self.assertGreater(result["rayleigh_Hz"], result["analytical_Hz"])
        self.assertAlmostEqual(result["rayleigh_Hz"] / result["analytical_Hz"],
                               math.sqrt(162 / 13) / result["first_dimensionless_root"]**2)

    def test_reject_invalid_dimensions_and_underintegration(self):
        with self.assertRaises(ValueError):
            span_integrals(self.length, 4)
        with self.assertRaises(ValueError):
            reduced_frequency(0, 22.1, self.wing["chord_m"])
        with self.assertRaises(ValueError):
            span_integrals(float("nan"), 10)
