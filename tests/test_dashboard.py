import unittest
from statistics import mean

from dashboard.export import HERE, bundle, render, standalone


class DashboardTests(unittest.TestCase):
    def test_offline_snapshot_matches_results(self):
        snapshot = (HERE / "data.js").read_text(encoding="utf-8")
        self.assertEqual(snapshot, render(), "Rebuild with python dashboard/export.py")
        html = standalone(snapshot)
        self.assertIn(snapshot, html)
        self.assertNotIn("<script defer src=", html)
        self.assertNotIn('href="style.css"', html)
        self.assertNotIn('"wing.svg"', html)

    def test_held_out_scores_and_missing_predictions(self):
        data = bundle()
        self.assertEqual(len(data["cases"]), 96)
        test = {r["run"]: r for r in data["cases"] if r["split"] == "test"}
        self.assertEqual(len(test), 17)
        self.assertEqual(test.keys(), data["predictions"].keys())
        self.assertEqual(test[75]["solver_status"], "divergence")
        self.assertNotIn("U_mps", data["predictions"][75]["solver"])
        for method in ("pinn", "labels", "idw", "solver"):
            scores = data["metrics"]["test"][method]
            for target, prediction, measured in (("U", "U_mps", "reported_mps"),
                                                  ("f", "f_Hz", "reported_Hz")):
                with self.subTest(method=method, target=target):
                    errors = [100 * abs(models[method][prediction] / test[run][measured] - 1)
                              for run, models in data["predictions"].items() if prediction in models[method]]
                    self.assertEqual(len(errors), scores["valid"])
                    self.assertAlmostEqual(mean(errors), scores[target]["mape_pct"])
