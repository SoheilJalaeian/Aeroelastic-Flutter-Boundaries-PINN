import json
import unittest
from collections import Counter
from dataclasses import replace

import numpy as np
import torch
from scipy.constants import foot, inch, lbf

from evaluate import case_score, phase_delta_deg, summarize
from measurements import read_tunnel, split_runs
from physics import matrices, residual, shapes
from pilot import ROOT
from reference import branches, first_crossing, growth, state_matrix
from train import inverse_distance, physics_loss, tensors


class TunnelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads((ROOT / "config.json").read_text())
        cls.wing, cls.runs = read_tunnel(cls.cfg["tn1594_sha256"])
        cls.condition = cls.runs[29].condition
        cls.a = matrices(cls.wing, cls.condition, .01)

    def test_hash_required(self):
        for name in self.cfg["tn1594_sha256"]:
            with self.subTest(source=name), self.assertRaisesRegex(ValueError, name):
                read_tunnel(dict(self.cfg["tn1594_sha256"], **{name: "changed"}))

    def test_geometry_and_units(self):
        self.assertAlmostEqual(self.wing.GJ_Nm2, 198.591174, places=6)
        self.assertAlmostEqual(self.wing.cg_offset_m, .0034544)
        self.assertAlmostEqual(self.wing.mass_kg, 3.48 * .45359237)
        self.assertAlmostEqual(self.condition.station_m, 29 * inch)
        self.assertAlmostEqual(self.condition.offset_m, .687 * 4 * inch)
        self.assertAlmostEqual(self.condition.inertia_EA_kgm2, 2.68 * .0384 * inch * lbf)
        self.assertAlmostEqual(self.runs[29].speed_mps, 235.5 * foot)
        self.assertAlmostEqual(self.condition.rho_kg_m3, .002281 * 14.59390294 / foot**3)
        self.assertAlmostEqual(self.runs[86].condition.offset_m, -.818 * 4 * inch)
        self.assertIsNone(self.runs[4].condition.station_m)

    def test_all_pages_and_exclusions(self):
        self.assertEqual(Counter(r.page for r in self.runs), {9:17, 10:23, 11:21, 12:15, 13:20})
        self.assertIsNone(self.runs[9].frequency_Hz)
        self.assertEqual(self.runs[10].frequency_Hz, 0)
        self.assertIsNone(self.runs[25].frequency_Hz)
        self.assertEqual(self.runs[25].status, "divergence")
        self.assertTrue(self.runs[43].plate)
        self.assertFalse(self.runs[44].plate)
        self.assertEqual([r.run for r in self.runs if r.status == "ambiguous"], [34, 42, 94])

    def test_splits_are_disjoint_and_do_not_use_numeric_outcomes(self):
        cfg = self.cfg["study"]
        splits = split_runs(self.runs, cfg)
        self.assertEqual(Counter(splits.values()), dict(train=25, validation=16, test=17,
                         end_plate=10, divergence=24, ambiguous=3, missing_frequency=1))
        self.assertEqual(splits, split_runs([replace(r, speed_mps=1) for r in self.runs], cfg))
        by_group = {}
        inputs = set()
        for r in self.runs:
            if r.eligible:
                group = r.weight, r.condition.station_m
                self.assertEqual(by_group.setdefault(group, splits[r.run]), splits[r.run])
                x = tuple(r.condition.features(self.wing))
                self.assertNotIn(x, inputs)
                inputs.add(x)
        self.assertEqual(len(by_group), 53)
        self.assertEqual(Counter(by_group.values()), dict(train=24, validation=14, test=15))

    def test_mass_signs_and_attachment(self):
        for run in self.runs:
            a = matrices(self.wing, run.condition, .01)
            for mass in (a.Ms, a.M):
                np.testing.assert_array_equal(mass.T, mass)
                self.assertGreater(np.linalg.eigvalsh(mass).min(), 0)
            self.assertGreater(a.D[0,0], 0)
            self.assertGreater(a.G[0,1], 0)
            self.assertLess(a.G[1,1], 0)
        bare = matrices(self.wing, self.runs[4].condition, .01)
        c = self.condition
        phi, psi = shapes(29 / 48)
        expected = [[c.payload_kg * phi**2, c.payload_kg * c.offset_m * phi * psi],
                    [c.payload_kg * c.offset_m * phi * psi, c.inertia_EA_kgm2 * psi**2]]
        np.testing.assert_allclose(self.a.Ms - bare.Ms, expected)
        with self.assertRaises(ValueError):
            matrices(self.wing, replace(c, inertia_EA_kgm2=0), .01)

    def test_zero_flow_keeps_added_mass(self):
        a = self.a
        mat = state_matrix(a, 0)
        self.assertGreater(np.linalg.norm(a.Ma), 0)
        np.testing.assert_allclose((a.Ms+a.Ma) @ mat[2:], -np.hstack((a.K,a.C)), atol=1e-11)
        self.assertFalse(np.allclose(a.Ms @ mat[2:, :2], -a.K))

    def test_vacuum_no_crossing(self):
        a = matrices(self.wing, replace(self.condition, rho_kg_m3=0.), .01)
        for term in (a.Ma, a.D, a.G):
            np.testing.assert_array_equal(term, 0.)
        np.testing.assert_array_equal(state_matrix(a, 0), state_matrix(a, 150))
        result = first_crossing(a, self.wing.chord_m, 160, 1)
        self.assertEqual(result.status, "no_crossing")
        self.assertIsNone(result.speed)

    def test_real_crossing_matches_static_stiffness(self):
        a = matrices(self.wing, self.runs[10].condition, .01)
        result = first_crossing(a, self.wing.chord_m, 160, 1)
        self.assertEqual(result.status, "divergence")
        self.assertAlmostEqual(result.speed, np.sqrt(-a.K[1,1]/a.G[1,1]), places=7)
        self.assertIsNone(result.frequency)
        self.assertIsNone(result.ratio)

    def test_instability_at_start_and_bad_sweep(self):
        result = first_crossing(self.a._replace(C=-self.a.C), self.wing.chord_m, 160, 1)
        self.assertEqual(result.status, "unstable_at_start")
        with self.assertRaises(ValueError):
            first_crossing(self.a, self.wing.chord_m, 160, 0)

    def test_flutter_refinement_and_eigenvector(self):
        c = self.wing.chord_m
        result = first_crossing(self.a, c, 160, 1)
        fine = first_crossing(self.a, c, 160, .25)
        self.assertEqual(result.status, "flutter")
        self.assertAlmostEqual(result.speed, fine.speed, places=7)
        # Solver regression on TN 1594 run 30. It is intentionally distinct from the measurement.
        self.assertAlmostEqual(result.speed, 33.301820766, places=6)
        self.assertAlmostEqual(result.frequency, 22.39796339, places=6)
        self.assertLess(result.below, 0)
        self.assertGreater(result.above, 0)
        self.assertLess(np.linalg.norm(residual(self.a, c, result.speed,
                                               result.frequency, result.ratio)), 1e-8)
        speeds = np.arange(161)
        np.testing.assert_allclose(branches(self.a, speeds).real.max(1), growth(self.a, speeds))

    def test_torch_loss_matches_independent_complex_residual(self):
        c = self.wing.chord_m
        out = torch.tensor([[60., 14., .3, -.1]], dtype=torch.float64, requires_grad=True)
        loss = physics_loss(out, tensors([self.a]), c)
        expected = np.linalg.norm(residual(self.a, c, 60., 14., .3-.1j))**2
        self.assertAlmostEqual(loss.item(), expected)
        loss.backward()
        self.assertTrue(torch.isfinite(out.grad).all())

    def test_invalid_prediction_accounting_and_wrapping(self):
        ref = first_crossing(self.a, self.wing.chord_m, 160, 1)
        scores = [case_score(self.runs[29], "pinn", x, self.wing, self.a, ref)
                  for x in (None, [-1,1], [np.nan,1], [71.7804,14.29])]
        result = summarize(scores)
        self.assertEqual(result["invalid"], 3)
        self.assertAlmostEqual(result["U"]["mape_pct"], 0.)
        self.assertAlmostEqual(phase_delta_deg(np.exp(1j*np.deg2rad(-179)),
                                                np.exp(1j*np.deg2rad(179))), 2.)

    def test_inverse_distance_exact_on_anchors(self):
        x = np.array([r.condition.features(self.wing) for r in self.runs[:6]])
        labels = np.array([[r.speed_mps, r.frequency_Hz] for r in self.runs[:6]])
        np.testing.assert_array_equal(inverse_distance(x, labels, x), labels)
