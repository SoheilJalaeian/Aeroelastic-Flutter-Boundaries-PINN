"""Train on verified wind-tunnel runs or inspect a measured configuration."""

import argparse
import csv
import importlib.metadata
import json
import os
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

import pilot
from evaluate import classification, evaluate, targets
from measurements import read_tunnel, sha256, split_runs
from physics import matrices, reduced_frequency
from reference import first_crossing
from train import ensemble, inverse_distance, paired_fits

ROOT = Path(__file__).resolve().parent


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def save_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def system_for(wing, run, cfg):
    return matrices(wing, run.condition, cfg["solver"]["damping_fraction"],
                    cfg["stage0"]["quadrature_order"])


def solve(system, wing, cfg, fine=False):
    solver = cfg["solver"]
    return first_crossing(system, wing.chord_m, solver["max_speed_mps"],
                          solver["fine_step_mps" if fine else "step_mps"])


def case_record(r, wing, split, direct, fine):
    ratio = direct.ratio if direct else None
    return dict(run=r.run, printed_page=r.page, split=split, weight=r.weight,
                **asdict(r.condition), end_plate=r.plate, observation=r.observation,
                observed_status=r.status, reported_mps=r.speed_mps, reported_Hz=r.frequency_Hz,
                observed_k=reduced_frequency(r.speed_mps, r.frequency_Hz, wing.chord_m)
                if r.status == "flutter" else None, solver_status=direct.status if direct else None,
                crossing_mps=direct.speed if direct else None, flutter_Hz=direct.frequency if direct else None,
                ratio_re=ratio.real if ratio is not None else None,
                ratio_im=ratio.imag if ratio is not None else None,
                growth_below=direct.below if direct else None,
                growth_above=direct.above if direct else None,
                fine_status=fine.status if fine else None, fine_mps=fine.speed if fine else None,
                sweep_agreement=bool(direct.status == fine.status and
                                     (direct.speed is None or abs(direct.speed - fine.speed) <= .01))
                if direct else None)


def inputs(wing, rows):
    return np.array([r.condition.features(wing) for r in rows])


def labels(rows):
    return np.array([[r.speed_mps, r.frequency_Hz] for r in rows])


def study(config, out):
    cfg = json.loads(config.read_text(encoding="utf-8"))
    settings = cfg["study"]
    seeds = settings["training_seeds"]
    if len(set(seeds)) != len(seeds) or len(seeds) < 2:
        raise ValueError("Use at least two distinct paired seeds")
    stage0 = pilot.run(config, out / "stage0")
    wing, runs = read_tunnel(cfg["tn1594_sha256"])
    splits = split_runs(runs, settings)
    folder = out / "study" / stage0.name
    folder.mkdir(parents=True, exist_ok=False)
    save_json(folder / "config.json", cfg)
    save_json(folder / "wing_si.json", asdict(wing))
    save_json(folder / "splits.json", {k: [r.run for r in runs if splits[r.run] == k]
                                       for k in sorted(set(splits.values()))})
    env = json.loads((stage0 / "environment.json").read_text(encoding="utf-8"))
    env["matplotlib"] = importlib.metadata.version("matplotlib")
    env["code_sha256"] = {p.name: sha256(p) for p in sorted(ROOT.glob("*.py"))}
    save_json(folder / "environment.json", env)
    train = [r for r in runs if splits[r.run] == "train"]
    val = [r for r in runs if splits[r.run] == "validation"]
    x, y = inputs(wing, train), labels(train)
    vx, vy = inputs(wing, val), labels(val)
    systems = {r.run: system_for(wing, r, cfg) for r in runs if not r.plate}
    print(f"Fitting paired networks on {len(train)} experimental runs in {folder}", flush=True)
    history, fits = paired_fits(folder, settings, wing.chord_m, x, y,
                                [systems[r.run] for r in train], vx, vy)
    save_csv(folder / "losses.csv", history)
    save_json(folder / "fits.json", fits)
    val_idw = 100 * np.mean(abs(inverse_distance(x, y, vx) / vy - 1), axis=0)
    # Freeze before computing any test scores. No feedback path to training.
    freeze = dict(utc=datetime.now(timezone.utc).isoformat(), code=env["code_sha256"],
                  files={p.name: sha256(p) for p in sorted(folder.iterdir())})
    save_json(folder / "freeze.json", freeze)
    test = [r for r in runs if splits[r.run] == "test"]
    tx = inputs(wing, test)
    start = perf_counter()
    direct = {i: solve(a, wing, cfg) for i, a in systems.items()}
    elapsed = perf_counter() - start
    fine = {i: solve(a, wing, cfg, True) for i, a in systems.items()}
    records = [case_record(r, wing, splits[r.run], direct.get(r.run), fine.get(r.run)) for r in runs]
    save_csv(folder / "cases.csv", records)
    predictions, spreads = {}, {}
    for method in ("labels", "pinn"):
        mean, std, draws = ensemble(folder, seeds, tx, method)
        cols = 2 if method == "labels" else 4
        predictions[method] = mean[:, :cols]
        spreads[method] = std[:, :2]
        for seed, draw in zip(seeds, draws, strict=True):
            predictions[f"{method}_{seed}"] = draw[:, :cols]
    start = perf_counter()
    predictions["idw"] = inverse_distance(x, y, tx)
    idw_seconds = perf_counter() - start
    predictions["solver"] = [[direct[r.run].speed, direct[r.run].frequency]
                             if direct[r.run].status == "flutter" else None for r in test]
    rows, metrics = evaluate(test, wing, systems, direct, predictions, spreads)
    save_csv(folder / "predictions.csv", rows)
    result = dict(counts=dict(Counter(splits.values())), groups={
        name: len({(r.weight, r.condition.station_m) for r in runs if splits[r.run] == name})
        for name in ("train", "validation", "test")},
        classification=classification(runs, direct), solver_calls=2 * len(systems),
        solver_seconds_coarse=elapsed, idw_seconds_test=idw_seconds,
        idw_validation_mape_pct=val_idw.tolist(),
        sweep_disagreements=[row["run"] for row in records if row["sweep_agreement"] is False],
        test=metrics, targets=targets(metrics, fits))
    save_json(folder / "metrics.json", result)
    os.environ.setdefault("MPLCONFIGDIR", str(out.resolve() / ".mplconfig"))
    from report import publish
    eligible = [r for r in runs if r.eligible]
    mean, sd, _ = ensemble(folder, seeds, inputs(wing, eligible))
    publish(folder, cfg, eligible, splits, systems, direct, mean, sd, rows, result)
    (out / "latest.txt").write_text(folder.name + "\n", encoding="ascii")
    return folder


def inspect(model_dir, run_id, compare):
    folder = model_dir
    if (folder / "latest.txt").exists():
        folder = folder / "study" / (folder / "latest.txt").read_text().strip()
    freeze = json.loads((folder / "freeze.json").read_text(encoding="utf-8"))
    for name, digest in freeze["files"].items():
        if (name.endswith(".pt") or name in ("config.json", "splits.json")) and sha256(folder / name) != digest:
            raise ValueError(f"Frozen artifact changed: {name}")
    cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    torch.set_num_threads(cfg["stage0"]["cpu_threads"])
    wing, runs = read_tunnel(cfg["tn1594_sha256"])
    if run_id not in range(1, len(runs)+1):
        raise ValueError("Choose a TN 1594 run from 1 to 96")
    run = runs[run_id-1]
    if not run.eligible:
        raise ValueError(f"Run {run_id} excluded ({'end plate' if run.plate else run.status}). See cases.csv.")
    splits = json.loads((folder / "splits.json").read_text())
    split = next(name for name, ids in splits.items() if run_id in ids)
    mean, sd, _ = ensemble(folder, cfg["study"]["training_seeds"], inputs(wing, [run]))
    U, f, re, im = mean[0]
    ratio = complex(re, im)
    print(f"TN 1594 run {run_id} ({split}), weight {run.weight}, density {run.condition.rho_kg_m3:.4f} kg/m^3")
    print(f"PINN  {U:.4f} m/s, {f:.4f} Hz, k={reduced_frequency(U, f, wing.chord_m):.4f}")
    print(f"Seed SD  {sd[0,0]:.4f} m/s, {sd[0,1]:.4f} Hz")
    print(f"Model tip ratio {ratio:.5f}, magnitude {abs(ratio):.5f}, phase {np.angle(ratio, deg=True):.2f} deg")
    if compare:
        direct = solve(system_for(wing, run, cfg), wing, cfg)
        print(f"Measured  {run.speed_mps:.4f} m/s, {run.frequency_Hz:.4f} Hz ({run.observation})")
        print(f"Solver  {direct.status}", end="")
        if direct.speed is not None:
            print(f" at {direct.speed:.4f} m/s", end="")
        if direct.ratio is not None:
            print(f", {direct.frequency:.4f} Hz, ratio {direct.ratio:.5f}", end="")
        print()
    print("Conditional on observed flutter. Research use only. No flight clearance.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    full = commands.add_parser("all")
    full.add_argument("--config", type=Path, default=ROOT / "config.json")
    full.add_argument("--out", type=Path, default=ROOT / "outputs")
    query = commands.add_parser("predict")
    query.add_argument("--model-dir", type=Path, default=ROOT / "outputs"
                       if (ROOT / "outputs/latest.txt").is_file() else ROOT / "results")
    query.add_argument("--run", type=int, required=True)
    query.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    if args.command == "all":
        print(study(args.config, args.out) / "report.md")
    else:
        try:
            inspect(args.model_dir, args.run, args.compare)
        except (OSError, ValueError) as error:
            parser.error(str(error))
