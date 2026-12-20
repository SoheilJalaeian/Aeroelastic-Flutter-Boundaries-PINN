import csv
import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from uuid import uuid4

from measurements import sha256
from run import ROOT, inspect, save_json, study


class PipelineTests(unittest.TestCase):
    def test_short_fit_save_reload_and_compare(self):
        # Real records and full split, shortened optimizer schedule for the smoke test.
        cfg = json.loads((ROOT / "config.json").read_text())
        cfg["study"].update(updates=3, log_interval=2)
        out = ROOT / "outputs" / f"test-{uuid4().hex}"
        out.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, out)
        self.check_run(cfg, out)

    def check_run(self, cfg, out):
        config = out / "short.json"
        save_json(config, cfg)
        with redirect_stdout(io.StringIO()):
            folder = study(config, out)
        self.assertEqual(len(list(folder.glob("*.png"))), 4)
        self.assertEqual(len(list(folder.glob("*.pt"))), 6)
        self.assertTrue((folder / "report.md").is_file())
        frozen = json.loads((folder / "freeze.json").read_text())
        for name, digest in frozen["files"].items():
            self.assertEqual(sha256(folder / name), digest)
        splits = json.loads((folder / "splits.json").read_text())
        with (folder / "predictions.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        methods = {r["method"] for r in rows}
        self.assertEqual(len(methods), 10)
        for method in methods:
            self.assertCountEqual([int(r["run"]) for r in rows if r["method"] == method],
                                  splits["test"])
        metrics = json.loads((folder / "metrics.json").read_text())
        self.assertFalse(metrics["targets"]["100_measured_runs"])
        self.assertEqual(metrics["sweep_disagreements"], [])
        self.assertEqual(metrics["solver_calls"], 172)
        text = io.StringIO()
        with redirect_stdout(text):
            inspect(out, 30, True)
        self.assertIn("71.7804 m/s", text.getvalue())
        self.assertIn("33.3018 m/s", text.getvalue())
        for invalid in (0, 10, 11, 34, 43, 97):
            with self.assertRaises(ValueError):
                inspect(folder, invalid, False)
        (folder / "pinn_42.pt").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Frozen artifact changed"):
            inspect(out, 30, False)
