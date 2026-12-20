"""Optional, validation-only sensitivity check. Never reads test targets for scoring."""

import json
from datetime import datetime, timezone

import numpy as np
import torch

from measurements import read_tunnel, split_runs
from run import ROOT, inputs, labels, save_csv, system_for
from train import paired_fits


def compare():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    torch.set_num_threads(cfg["stage0"]["cpu_threads"])
    wing, runs = read_tunnel(cfg["tn1594_sha256"])
    split = split_runs(runs, cfg["study"])
    train = [r for r in runs if split[r.run] == "train"]
    val = [r for r in runs if split[r.run] == "validation"]
    systems = [system_for(wing, r, cfg) for r in train]
    folder = ROOT / "outputs" / "validation" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    results = []
    for weight in (1., .1, .01, .001):
        trial = folder / str(weight)
        trial.mkdir(parents=True)
        settings = dict(cfg["study"], physics_weight=weight)
        history, fits = paired_fits(trial, settings, wing.chord_m, inputs(wing, train),
                                    labels(train), systems, inputs(wing, val), labels(val))
        save_csv(trial / "losses.csv", history)
        results.extend(dict(weight=weight, **fit) for fit in fits.values())
        scores = [m[k] for m in fits.values() if m["model"].startswith("pinn")
                  for k in ("val_speed_pct", "val_frequency_pct")]
        print(weight, np.mean(scores), flush=True)
    save_csv(folder / "validation.csv", results)
    print(folder)


if __name__ == "__main__":
    compare()
