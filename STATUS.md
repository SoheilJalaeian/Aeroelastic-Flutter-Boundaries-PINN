# Project snapshot and checklist

**Updated 2026-12-19, Toronto · Stage 0 foundation verified**  
[Run instructions](README.md) · [Source and units](data/README.md) · [Original roadmap](ROADMAP.md)

| Question | Current answer |
|---|---|
| What runs today? | Offline source checks, SI conversion, reduced frequency, eight shape constraints, five span integrals and a beam frequency comparison. |
| What passed? | 9 of 9 tests, including repeat-run consistency. |
| What data are available? | One published wing experiment with 11 mass stations. Eight single pairs, one ambiguous record and two divergence records. |
| What has been trained? | No network. Zero training labels, validation cases or final test cases have been assigned. |
| What comes next? | Establish a measured wing family with known $GJ$ and chordwise $x$. Continue analytical matrix and sign checks independently. |

## Decision affecting the roadmap

The roadmap's first time block is treated as Stage 0. Its original pilot requires a synthetic 17 × 17 grid. The factual-data requirement excludes that grid, so the executed pilot checks the environment and calculations against published inputs and analytical results. **The original center regression and finite validation MAPE remain unverified.** The roadmap's numerical targets and planning results are historical context only.

The [NACA source](data/README.md) varies a concentrated mass along the span. It cannot supply the proposed two-input study. Before defining a split, document the measured design coverage, independence of configurations, measurement uncertainty and available onset observations. If the evidence cannot support the planned counts, report the shortfall and revise the study design explicitly.

## Checklist

### Stage 0 · Foundation

- [x] Check Python, NumPy, SciPy and PyTorch imports. Record versions and pin direct dependencies.
- [x] Separate active numerical settings from proposed training parameters and seeds.
- [x] Archive the report, verify transcriptions and preserve missing values and footnotes.
- [x] Convert source units and compute reduced frequency for the eight eligible rows.
- [x] Verify the six boundary conditions, both tip values and all five span integrals.
- [x] Compare the Rayleigh estimate to the analytical cantilever bending solution.
- [x] Run the tests and pilot. Preserve each run's configuration, inputs by hash, environment and results.
- [x] Document reproducible commands, limitations and milestone history.

### Remaining roadmap work

- [ ] **Data compatibility.** Find published measured designs with matching geometry, inertia reference axis, stiffness, damping, fluid conditions, $GJ$, $x$ and observed instability type. Record source locations and units per case.
- [ ] **Shared physics.** Extend `physics.py` with structural, added-mass and aerodynamic matrices. Test mass positivity, force signs, zero density and zero flow independently.
- [ ] **Reference solver.** Implement `reference.py` for first-crossing detection, refinement, signed growth checks, complex mode ratios and explicit non-flutter statuses. Verify against documented compatible cases and repeat with a finer sweep.
- [ ] **Study design.** Audit whether 25 training labels, 16 validation cases and 100 independent test cases are available. Record split IDs, duplicate checks and solver calls separately. Keep held-out outcomes closed until settings freeze.
- [ ] **Baselines and PINN.** Implement `train.py`, paired seeds, loss histories, checkpoint selection and reload checks. Check whether measured inputs support bilinear interpolation. Compare on identical labels.
- [ ] **Independent evaluation.** Freeze settings and `evaluate.py`. Score speed, frequency, coverage, mode ratio, phase, stability and seed variability. Record failures and assess the [roadmap targets](ROADMAP.md#evaluation-and-acceptance).
- [ ] **Delivery.** Complete `run.py`, input bounds, solver comparison, four figures and report. Verify the full pipeline in a fresh output folder and update the README.

## Verified numerical snapshot

Run ID **`20261220T000205.981070Z`** in [local run history](outputs/README.md), recorded at 19:02 Toronto time on December 19. The folder name uses UTC.

| Check | Recorded result |
|---|---:|
| Largest relative difference across five span integrals | 3.33 × 10⁻¹⁶ |
| Analytical first bending frequency | 6.64972 Hz |
| Rayleigh first bending frequency | 6.67634 Hz |
| Relative difference, Rayleigh above analytical | 0.40032% |

Both frequencies describe the same uncoupled, uniform beam in vacuum. This comparison quantifies the bending trial-function approximation. It provides no estimate of flutter prediction error.

## Milestone history

At each milestone, update the snapshot and checklist above, then **append** a row below without deleting previous entries. Record local time with offset, the change, evidence or run ID, and the next action. Preserve unsuccessful results and decisions that change scope.

| Toronto time | Change | Evidence | Next action |
|---|---|---|---|
| 2026-12-19 18:58 −05:00 | Reviewed the original roadmap and identified the synthetic-data conflict. | [Wing family](ROADMAP.md#wing-family) and environment import check | Verify a published source. |
| 2026-12-19 18:59 −05:00 | Verified the NACA scan and distinguished the measured columns from the calculated ones. | [Tables III and IV](data/raw/naca-tr-1390.pdf#page=7) | Check units and analytical calculations. |
| 2026-12-19 19:01 −05:00 | Four beam tests passed. The expanded suite hit a Windows temporary-directory permission error. | Eight passes and one test setup error | Isolate temporary test runs under the workspace. |
| 2026-12-19 19:02 −05:00 | Verified the Stage 0 pilot after relocating test output. | 9/9 passed. Run `20261220T000205.981070Z`. | Establish compatible data and extend shared physics. |
