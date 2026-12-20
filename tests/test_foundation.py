import csv
import json
import math
import shutil
import unittest
from uuid import uuid4

from measurements import read_experiment
from pilot import ROOT, run


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = ROOT / "config.json"
        cls.hashes = json.loads(cls.config.read_text(encoding="utf-8"))["stage0"]["raw_sha256"]
        cls.wing, records = read_experiment(cls.hashes)
        cls.stations = {row["mass_station_fraction"]: row for row in records}

    def test_source_integrity_required(self):
        with self.assertRaisesRegex(ValueError, "table_iv.csv"):
            read_experiment({**self.hashes, "table_iv.csv": ""})

    def test_table_iii_dimensions(self):
        self.assertAlmostEqual(self.wing["chord_m"], 0.2032)
        self.assertAlmostEqual(self.wing["span_m"], 1.2192)
        self.assertAlmostEqual(self.wing["mass_kg_per_m"], 1.294146, places=6)
        self.assertAlmostEqual(self.wing["GJ_Nm2"], 198.591174, places=6)

    def test_experimental_columns_and_reduced_frequency(self):
        self.assertEqual(len(self.stations), 11)
        root = self.stations["0"]
        self.assertAlmostEqual(root["reported_speed_mps"], 228 * 1609.344 / 3600)
        self.assertEqual(root["frequency_Hz"], 22.1)
        # Check omega*b/U in the original inch-second system.
        self.assertAlmostEqual(root["reduced_frequency"], 2 * math.pi * 22.1 * 4 / (228 * 17.6))

    def test_footnotes_and_missing_measurements_survive(self):
        two_modes = self.stations["0.354"]
        self.assertEqual(two_modes["status"], "ambiguous")
        self.assertEqual((two_modes["frequency_Hz"], two_modes["second_frequency_Hz"]),
                         (16.3, 26.8))
        self.assertIsNone(two_modes["reduced_frequency"])
        self.assertIsNone(self.stations["0.625"]["reported_speed_mps"])
        self.assertAlmostEqual(self.stations["0.938"]["reported_speed_mps"], 261 * 0.44704)
        for key in ("0.625", "0.938"):
            self.assertEqual(self.stations[key]["status"], "divergence")
            self.assertIsNone(self.stations[key]["frequency_Hz"])
            self.assertIsNone(self.stations[key]["reduced_frequency"])

    def test_repeat_run_preserves_history(self):
        tmp = ROOT / "outputs" / f"test-{uuid4().hex}"
        tmp.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, tmp)
        first = run(self.config, tmp)
        second = run(self.config, tmp)
        with self.subTest("outputs"):
            self.assertNotEqual(first, second)
            for name in ("config.json", "checks.json", "experiment_si.csv"):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())
            checks = json.loads((first / "checks.json").read_text())
            self.assertEqual(checks["experimental_records"],
                             {"single_pair": 8, "ambiguous": 1, "divergence": 2})
            self.assertFalse(checks["model_trained"])
            with (first / "experiment_si.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 11)
            self.assertEqual(sum(bool(row["reduced_frequency"]) for row in rows), 8)
            self.assertEqual(rows[6]["reported_speed_mps"], "")
            env = json.loads((first / "environment.json").read_text())
            self.assertEqual(env["device"], "cpu")
            self.assertTrue(all(env[name] for name in ("python", "torch", "numpy", "scipy")))
