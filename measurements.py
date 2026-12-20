"""Load the two NACA sources separately and convert their original units to SI."""

import csv
import hashlib
import json
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.constants import foot, g, inch, lbf, mph

from physics import reduced_frequency


RAW = Path(__file__).resolve().parent / "data" / "raw"
SOURCES = ("naca-tr-1390.pdf", "table_iii.json", "table_iv.csv")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_experiment(checksums):
    for filename in SOURCES:
        if sha256(RAW / filename) != checksums[filename]:
            raise ValueError(f"Source changed. Review {filename} against NACA TR 1390")

    raw = json.loads((RAW / "table_iii.json").read_text(encoding="utf-8"))
    wing = {
        "chord_m": 2 * raw["half_chord_in"] * inch,
        "span_m": raw["span_in"] * inch,
        "mass_kg_per_m": raw["mass_per_length_lbf_s2_per_in2"] * lbf / inch**2,
        "EI_Nm2": raw["EI_lbf_in2"] * lbf * inch**2,
        "GJ_Nm2": raw["GJ_lbf_in2"] * lbf * inch**2,
    }
    if not all(isfinite(v) and v > 0 for v in wing.values()):
        raise ValueError("Invalid Table III properties")

    with (RAW / "table_iv.csv").open(encoding="utf-8", newline="") as stream:
        records = [convert_row(row, wing["chord_m"]) for row in csv.DictReader(stream)]
    return wing, records


def convert_row(row, chord_m):
    # TR 1390 p. 1391, Table IV, experimental columns and notes b and d.
    status = {"": "single_pair", "b": "ambiguous", "d": "divergence"}[row["footnote"]]
    speed = float(row["speed_mph"]) * mph if row["speed_mph"] else None
    frequency = float(row["frequency_cps"]) if row["frequency_cps"] else None
    second = float(row["second_frequency_cps"]) if row["second_frequency_cps"] else None
    k = None
    if status == "single_pair":
        k = reduced_frequency(speed, frequency, chord_m)
    return {
        "mass_station_fraction": row["mass_station_fraction"],
        "status": status,
        "reported_speed_mps": speed,
        "frequency_Hz": frequency,
        "second_frequency_Hz": second,
        "reduced_frequency": k,
        "footnote": row["footnote"],
    }


@dataclass(frozen=True)
class Wing:
    span_m: float
    chord_m: float
    mass_kg: float
    inertia_EA_kgm2: float
    EI_Nm2: float
    GJ_Nm2: float
    ea_fraction: float
    cg_offset_m: float


@dataclass(frozen=True)
class Condition:
    station_m: float | None
    payload_kg: float
    offset_m: float | None
    inertia_EA_kgm2: float
    rho_kg_m3: float

    def features(self, wing):
        # Normalize by wing properties. The bare wing contributes no point terms.
        mass = self.payload_kg / wing.mass_kg
        return [(self.station_m or 0) / wing.span_m, mass,
                mass * (self.offset_m or 0) * 2 / wing.chord_m,
                self.inertia_EA_kgm2 / wing.inertia_EA_kgm2, self.rho_kg_m3]


@dataclass(frozen=True)
class Run:
    run: int
    page: int
    weight: str
    condition: Condition
    speed_mps: float
    frequency_Hz: float | None
    observation: str
    plate: bool

    @property
    def status(self):
        if self.observation == "divergence":
            return "divergence"
        if self.observation in {"multiple", "debatable", "second_band"}:
            return "ambiguous"
        if self.frequency_Hz is None:
            return "missing_frequency"
        return "flutter"

    @property
    def eligible(self):
        return not self.plate and self.status == "flutter"


def read_tunnel(hashes):
    """NACA TN 1594, pp. 2–4, Tables I–II and Fig. 2. One row per numbered run."""
    for name in ("naca-tn-1594.pdf", "tn1594_runs.csv", "tn1594_weights.csv", "tn1594_wing.json"):
        if sha256(RAW / name) != hashes[name]:
            raise ValueError(f"Source changed. Review {name} against NACA TN 1594")
    data = json.loads((RAW / "tn1594_wing.json").read_text(encoding="utf-8"))
    chord = data["chord_in"] * inch
    wing = Wing(data["span_in"] * inch, chord, data["weight_lbf"] * lbf / g,
                data["inertia_EA_in_lbf_s2"] * inch * lbf, data["EI_lbf_in2"] * lbf * inch**2,
                data["GJ_lbf_in2"] * lbf * inch**2, data["elastic_axis_pct"] / 100,
                (data["cg_pct"] - data["elastic_axis_pct"]) / 100 * chord)

    with (RAW / "tn1594_weights.csv").open(newline="", encoding="utf-8") as stream:
        weights = {r["weight"]: (float(r["mass_ratio"]) * wing.mass_kg,
                                  float(r["offset_semichords"]) * chord / 2,
                                  float(r["inertia_ratio"]) * wing.inertia_EA_kgm2)
                   for r in csv.DictReader(stream)}
    weights["none"] = (0., None, 0.)
    runs = []
    with (RAW / "tn1594_runs.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            i = int(row["run"])
            page = next(p for p, end in enumerate([17, 40, 61, 76, 96], 9) if i <= end)
            station = float(row["station_in"]) * inch if row["station_in"] else None
            # 1 slug = 1 lbf s² / ft
            rho = float(row["rho_slug_ft3"]) * lbf / foot**4
            condition = Condition(station, *weights[row["weight"]], rho)
            f = float(row["ff_cps"]) if row["ff_cps"] else None
            run = Run(i, page, row["weight"], condition, float(row["true_fps"]) * foot,
                      f, row["observation"], bool(int(row["plate"])))
            if run.eligible:
                reduced_frequency(run.speed_mps, f, chord)
            runs.append(run)
    if [r.run for r in runs] != list(range(1, 97)) or len(weights) != 13:
        raise ValueError("Incomplete TN 1594 transcription")
    return wing, runs


def split_runs(runs, settings):
    """Shuffle complete weight/station groups, never individual repeat tests."""
    groups = {}
    splits = {}
    for r in runs:
        if r.eligible:
            groups.setdefault((r.weight, r.condition.station_m), []).append(r.run)
        else:
            splits[r.run] = "end_plate" if r.plate else r.status
    ids = list(groups.values())
    np.random.default_rng(settings["split_seed"]).shuffle(ids)
    for name in ("train", "validation"):
        remaining = settings[name + "_size"]
        for group in ids:
            if group[0] not in splits and len(group) <= remaining:
                splits.update(dict.fromkeys(group, name))
                remaining -= len(group)
        if remaining:
            raise ValueError(f"Insufficient complete groups for {name}")
    for group in ids:
        for i in group:
            splits.setdefault(i, "test")
    if "test" not in splits.values():
        raise ValueError("Empty test split")
    return splits
