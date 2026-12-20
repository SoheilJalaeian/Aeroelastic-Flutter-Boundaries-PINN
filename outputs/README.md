# Run history

Each successful `python pilot.py` run creates a fresh `stage0/<UTC timestamp>/` directory. Earlier runs are preserved. Generated files are ignored by Git.

| File | Contents |
|---|---|
| `environment.json` | UTC timestamp, platform, package versions, CPU settings and code hashes |
| `config.json` | Configuration used, including source hashes |
| `experiment_si.csv` | All 11 source rows converted to SI, with source flags and applicable reduced frequencies |
| `checks.json` | Counts, beam properties, quadrature checks and analytical comparison |

Use the timestamp to identify a run in [the milestone log](../STATUS.md). Save any results needed for long-term review alongside the corresponding source revision. Regenerate these files through the pilot to keep the inputs traceable.
