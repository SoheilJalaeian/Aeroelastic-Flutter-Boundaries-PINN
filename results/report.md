# Flutter on a cantilever with attached weights

Run `20261220T002535.029897Z` · [Run records](cases.csv) · [Held-out scores](predictions.csv) · [Metrics](metrics.json)

## Did physics help?

- **PINN** had the lowest speed MAPE. Adding physics changed the neural MAPE by **-1.33 percentage points**. The largest PINN speed error occurred on run 60 (bare wing, density 1.181 kg/m³).
- **Inverse-distance weighting** had the lowest frequency MAPE. Adding physics changed the neural MAPE by **+0.72 percentage points**. The largest PINN frequency error occurred on run 95 (weight 7a at 0.4064 m, density 1.066 kg/m³).

The comparison uses **25 training, 16 validation and 17 held-out runs** on a single wing.
The test set covers 15 distinct weight/station configurations. Each run has equal weight.
These are retrospective results on a public table reviewed during transcription. They cannot establish performance on another wing.

## Errors against wind-tunnel observations

MAPE, 95th percentile and maximum are absolute percentage errors. MAE uses the units in the header.
Unsuffixed neural rows average predictions across seeds before scoring. IDW uses four neighbors.
The direct solver is scored only for its oscillatory first crossings. Compare coverage before comparing errors.

| Method | Valid | U MAPE | U p95 | U max | MAE m/s | f MAPE | f p95 | f max | MAE Hz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| labels | 17 | 6.29 | 11.96 | 14.92 | 5.53 | 13.01 | 30.18 | 32.58 | 2.07 |
| labels_42 | 17 | 6.90 | 16.37 | 18.18 | 6.26 | 12.41 | 31.92 | 32.50 | 1.89 |
| labels_43 | 17 | 6.09 | 13.12 | 16.15 | 5.32 | 13.64 | 24.61 | 34.43 | 2.26 |
| labels_44 | 17 | 8.73 | 23.39 | 24.67 | 7.82 | 16.18 | 36.09 | 37.09 | 2.72 |
| pinn | 17 | 4.97 | 11.33 | 13.36 | 4.54 | 13.74 | 30.08 | 41.21 | 2.19 |
| pinn_42 | 17 | 5.43 | 17.54 | 19.40 | 5.08 | 21.97 | 66.42 | 68.05 | 4.05 |
| pinn_43 | 17 | 4.65 | 10.61 | 11.01 | 4.15 | 12.29 | 28.00 | 43.90 | 1.87 |
| pinn_44 | 17 | 7.84 | 26.73 | 28.02 | 7.20 | 14.17 | 34.55 | 40.73 | 2.24 |
| idw | 17 | 10.74 | 27.44 | 28.23 | 9.65 | 11.23 | 30.60 | 42.74 | 1.63 |
| solver | 16 | 41.77 | 52.64 | 53.61 | 34.67 | 75.22 | 110.96 | 172.21 | 11.30 |

![Test error distributions](errors.png)

The direct solver has the largest errors on both outputs. Each seed circle is one MAPE over all valid cases.

### Sensitivity to repeated configurations

Three held-out runs used the bare wing. As a secondary check after scoring, average errors within each
weight/station group first, then give each group equal weight. The primary scores above remain unchanged.

| Method | Speed MAPE | Frequency MAPE |
|---|---:|---:|
| Label-only network | 5.90% | 12.98% |
| PINN | 4.52% | 13.38% |
| Inverse-distance weighting | 9.70% | 11.16% |

## Experiment and calculation

[Runyan and Sewall, NACA TN 1594](https://ntrs.nasa.gov/citations/19930082244), Tables I–II, supply the weight properties, true speeds,
densities and frequencies. Of 96 runs, 10 end-plate tests, 24 other divergence reports,
3 ambiguous events and 1 incomplete pair were set aside.
The neural networks and IDW estimate speed and frequency conditional on flutter. They cannot decide whether flutter occurs.

The two-coordinate solver uses one bending shape, one twist shape, quasi-steady strip loads and assumed
1% damping. Across the 58 eligible runs it classified
48 as flutter and 10 as divergence.
It identified divergence on 23 of 24 reported no-plate divergence runs.
The 172 coarse and fine sweeps had 0 disagreements in status or onset exceeding 0.01 m/s.
One bending shape cannot represent observed second-bending events. Wake history, compressibility, finite-span flow and
attachment aerodynamics are omitted. Density is a measured tunnel condition at the event. No Mach number or indicated speed enters training.

![Run 31 growth and frequency](stability.png)

For run 31 the first calculated instability is flutter at 33.01 m/s.
The tunnel recorded 73.15 m/s. Numerical refinement cannot resolve that model discrepancy.

![Measured versus predicted](parity.png)

The gray crosses show a tendency for the solver to underestimate speed and overestimate frequency.
Training and validation points give context only. The bare wing was absent from training. Its predictions
extend beyond the training range in payload mass, which may contribute to the speed errors.

## Mode interpretation and checks

The PINN used residual weight 0.01 at the training inputs only.
Median normalized residual was 0.9013.
For 0/17 predictions, speeds 5% either side bracketed a solver flutter crossing with the correct growth signs.
Across 16 paired modes, mean absolute complex error was 1.719 and mean wrapped absolute phase error was 47.0°. The solver is the comparator for these diagnostics. The table supplies no measured complex tip ratios.

![Weight 5 slice](modes.png)

The upper bands describe training variability and omit measurement and model uncertainty.
The large mismatch in the lower panels and the residual make the mode estimates unreliable.
They describe relative motion for unit twist and give no post-onset amplitude.

### Original targets

- [ ] `100_measured_runs`
- [x] `all_available_valid`
- [ ] `speed_mape_and_p95`
- [ ] `frequency_mape_and_p95`
- [ ] `median_residual`
- [ ] `95_brackets`
- [x] `checkpoint_reload`

Unchecked criteria are unmet. The original 100-case targets exceed the available test sample.
The split and checkpoint rule were fixed before test scoring. See [freeze record](freeze.json),
[fit summaries](fits.json) and [training histories](losses.csv). Matplotlib 3.11.2 rendered the figures.

This is a research comparison only. Independent tests with measured damping, mode shapes, replicated onset
uncertainties and varying torsional rigidity would be needed to assess generalization. Do not use for flight clearance.
