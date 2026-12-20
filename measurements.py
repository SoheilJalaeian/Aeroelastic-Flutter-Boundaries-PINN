"""Read the verified NACA TR 1390 excerpts. Keep experiment and model separate."""

import csv
import hashlib
import json
from math import isfinite
from pathlib import Path

from scipy.constants import inch, lbf, mph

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
