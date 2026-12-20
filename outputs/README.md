# Run history

`python run.py all --config config.json --out outputs` creates a fresh `study/<UTC timestamp>/` folder and matching Stage 0 run. `latest.txt` points to the newest completed study. These local runs are ignored by Git. A [verified snapshot](../results/report.md) is included separately, along with [validation trials](../results/validation.csv) from `python validation.py`.

| Study artifact | Contents |
|---|---|
| `report.md` and four PNGs | Interpretation, solver branches, measured comparisons, errors and mode estimates |
| `cases.csv` | All 96 run IDs, printed pages, measured fields, exclusions, solver classifications and refinement checks. Blank solver fields mean unavailable or inapplicable. |
| `predictions.csv` | One row per test run and method including invalid predictions. MAPE uses absolute percentage error. Mode differences and stability checks use solver calculations. |
| `metrics.json` | Errors, denominators, worst cases, solver calls, timing, classifications, seed spread and target checks |
| `losses.csv`, `fits.json`, six `.pt` files | Training history, checkpoint steps, reload tests, model parameters and input/output scaling |
| `config.json`, `splits.json`, `wing_si.json`, `environment.json` | Source hashes, hyperparameters, run IDs, fixed wing, versions and code hashes |
| `freeze.json` | UTC timestamp and pre-evaluation hashes. Timings, timestamps and serialized file hashes may vary between runs. |

## Stage 0

Each successful `python pilot.py` run creates a fresh `stage0/<UTC timestamp>/` directory. Earlier runs are preserved. Generated files are ignored by Git.

| File | Contents |
|---|---|
| `environment.json` | UTC timestamp, platform, package versions, CPU settings and code hashes |
| `config.json` | Configuration used, including source hashes |
| `experiment_si.csv` | All 11 source rows converted to SI, with source flags and applicable reduced frequencies |
| `checks.json` | Counts, beam properties, quadrature checks and analytical comparison |

Use the timestamp to identify a run in [the milestone log](../STATUS.md). Save any results needed for long-term review alongside the corresponding source revision. Regenerate these files through the pilot to keep the inputs traceable.
