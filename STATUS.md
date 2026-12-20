# Study status and decision record

**Updated 2026-12-19, Toronto. Measured-data study completed and reproduced.**

[Run instructions](README.md) · [Experimental sources](data/README.md) · [Study report](results/report.md) · [Original roadmap](ROADMAP.md)

## Findings and scope

[The verified run](results/environment.json) used 25 labeled runs from NACA TN 1594. Validation used 16 runs and the held-out comparison used 17 runs. The PINN achieved 4.97% speed MAPE and 13.74% frequency MAPE. Adding the residual improved speed and worsened frequency relative to the paired neural baseline. IDW gave the lowest frequency MAPE. See [metrics and failed targets](results/metrics.json).

The report gives a single wing stiffness. It does not identify a response surface over varying torsional rigidity and distributed mass offset. The study therefore uses the observed attachment configurations and tunnel density. The full source was inspected for transcription, so this is retrospective evaluation. The original 100 independent test cases, synthetic center regression, grid, extra unlabeled synthetic points and bilinear interpolation were excluded. The optional 9-label sensitivity experiment was omitted. Generalization to new wings, data savings across budgets and flight safety remain unestablished.

## Completed work

- [x] Preserve the TR 1390 pilot and nine foundation checks. Verify its scan, transcriptions, boundary conditions, physical-span integrals and beam frequencies.
- [x] Archive TN 1594 and extract its fixed wing, 12 attachments and 96 run records. Record units, model assumptions, exclusions and possible dependencies.
- [x] Check coupled structural mass, eccentric weight terms, aerodynamic signs, added mass, zero density, zero flow, first instability and normalized mode residuals.
- [x] Keep repeated configurations in a single split. Record all [split IDs](results/splits.json) and solver statuses, including unavailable comparisons.
- [x] Fit three paired seeds and a four-neighbor IDW baseline. Choose physics weight by validation. Freeze configuration, scoring code and checkpoints before test scoring.
- [x] Score the available cases. Retain missed targets, uncertainty limitations and disagreement with the equations. Check both sweep spacings for all 86 no-plate runs.
- [x] Save six models, per-run CSVs, four figures, report and rerun commands. Verify all 23 tests, packaged CLI, frozen hashes and repeat-run outputs.

## Stage 0 record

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
| 2026-12-19 19:14 −05:00 | Archived a compatible source for attachment effects. One wing precludes stiffness inference. | [NACA TN 1594](data/README.md#naca-tn-1594) | Verify SI conversion and exclusions. |
| 2026-12-19 19:17 −05:00 | Hash check caught a typing error in the manifest. Corrected it against the source bytes. Found 58 usable pairs in 53 groups. | [Split audit](results/splits.json) | Fit paired methods using 25 measured labels. |
| 2026-12-19 19:21 −05:00 | Full physics weight worsened validation errors. The best of four weights was 0.01. | [Validation trials](results/validation.csv), run `20261220T002050.622465Z` | Freeze choices before scoring. |
| 2026-12-19 19:22 −05:00 | First full study missed both accuracy targets and all 17 stability brackets. No further model tuning. | `20261220T002234.651248Z` | Check plots, equations and repeatability. |
| 2026-12-19 19:25 −05:00 | The new pipeline test hit Windows temporary directory permissions. Used the existing workspace test pattern. All 23 passed. | [Test suite](tests/) | Reproduce in a fresh output folder. |
| 2026-12-19 19:27 −05:00 | Verified the same split IDs, identical case, prediction and history CSV bytes, and identical test scores. Added an equal-configuration summary after scoring. Verified packaged checksums and run 30. | [Snapshot](results/report.md), `20261220T002535.029897Z` | Additional wing families and measured damping are needed for a broader study. |
