"""Run Stage 0 without generating wing designs, labels, or train/test splits."""

import argparse
import csv
import json
import platform
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import scipy
import torch

from measurements import read_experiment, sha256
from physics import bending_check, shapes, span_integrals


ROOT = Path(__file__).resolve().parent


def check_boundaries(span_m):
    """Differentiate the actual shape functions with respect to physical span."""
    y = torch.tensor([0.0, span_m], dtype=torch.float64, requires_grad=True)
    phi, psi = shapes(y / span_m)

    def derivative(values):
        return torch.autograd.grad(values.sum(), y, create_graph=True)[0]

    slope = derivative(phi)
    curvature = derivative(slope)
    values = torch.stack([phi[0], slope[0], psi[0], curvature[1],
                          derivative(curvature)[1], derivative(psi)[1], phi[1], psi[1]])
    torch.testing.assert_close(values, y.new_tensor([0] * 6 + [1, 1]), rtol=0, atol=1e-12)


def run(config_path, out):
    config = json.loads(config_path.read_text(encoding="utf-8"))
    settings = config["stage0"]
    torch.set_num_threads(settings["cpu_threads"])
    wing, records = read_experiment(settings["raw_sha256"])
    length = wing["span_m"]
    check_boundaries(length)
    terms = span_integrals(length, settings["quadrature_order"])
    # Independent closed forms from polynomial integration over u in [0, 1].
    exact = (104 * length / 405, 37 * length / 105, 8 * length / 15,
             16 / (5 * length**3), 4 / (3 * length))
    np.testing.assert_allclose(terms, exact, rtol=settings["integral_rtol"], atol=0)
    beam = bending_check(length, wing["EI_Nm2"], wing["mass_kg_per_m"], terms)
    summary = {
        "source": "NACA TR 1390, p. 1391, Table III excerpt and Table IV experiment",
        "wing_si": wing,
        "experimental_records": dict(Counter(row["status"] for row in records)),
        "reduced_frequencies_computed": sum(r["reduced_frequency"] is not None for r in records),
        "boundary_and_tip_checks": "passed",
        "span_integrals": terms._asdict(),
        "max_integral_relative_error": float(np.max(np.abs(np.array(terms) / exact - 1))),
        "uncoupled_uniform_beam_in_vacuum": beam,
        "training_labels_used": 0,
        "model_trained": False,
    }
    now = datetime.now(timezone.utc)
    env = {
        "timestamp_utc": now.isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "torch": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "device": "cpu",
        "dtype": "float64",
        "code_sha256": {f: sha256(ROOT / f) for f in ("pilot.py", "physics.py", "measurements.py")},
    }
    folder = out / now.strftime("%Y%m%dT%H%M%S.%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    for name, obj in (("config", config), ("environment", env), ("checks", summary)):
        (folder / f"{name}.json").write_text(
            json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    with (folder / "experiment_si.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs" / "stage0")
    args = parser.parse_args()
    result = run(args.config, args.out)
    print(f"Stage 0 source, boundary and integration checks passed. Results in {result}")
    print("No flutter model was trained or evaluated.")
