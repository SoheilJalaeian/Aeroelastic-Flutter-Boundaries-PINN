# Can physics improve flutter predictions from 25 wind-tunnel runs?

[Interactive dashboard](#interactive-dashboard) · [Study report and figures](results/report.md) · [Measurements and exclusions](data/README.md) · [Reproduction record](STATUS.md) · [Original proposal](ROADMAP.md)

A PyTorch physics-informed neural network (PINN), a paired label-only network and inverse-distance weighting (IDW) predict true flutter speed and frequency for a cantilever with attached weights. All labels come from [Runyan and Sewall, NACA TN 1594](https://ntrs.nasa.gov/citations/19930082244). The eigenvalue calculation is an independent **model comparison** and supplies no labels.

**Physics helped speed and hurt frequency on this split.** Mean absolute percentage error (MAPE) on 17 held-out runs was

| Method | Speed | Frequency |
|---|---:|---:|
| PINN, mean of three seeds | **4.97%** | 13.74% |
| Label-only, mean of three seeds | 6.29% | 13.01% |
| IDW | 10.74% | **11.23%** |

None reached the proposed 2% error target on both outputs. The direct solver predicted flutter on 16 of those runs and divergence on one. No PINN speed bracketed a solver flutter crossing within ±5%. The learned mode ratios are unreliable. **Research use only. Do not use these estimates for flight clearance.**

![Measured and predicted flutter speed and frequency](results/parity.png)

## Interactive dashboard

Open [dashboard/index.html](dashboard/index.html) in a browser from your local copy of the project. Select **Play demo** for a one-minute guided comparison. Pause or advance at your own pace. The dashboard reads the included study snapshot offline and needs no server or Python environment.

- Select a held-out run from the menu or chart. Switch between speed and frequency to compare errors across methods.
- Drag the wing to rotate it. The animation uses the trial shapes from `physics.py` at 0.05× the predicted frequency. The profile, chord scale, amplitudes and phase are illustrative. The experiment supplies no measured complex mode shapes.
- Use **Run explorer** for all 96 source records, **Performance** for validation histories and test errors, and **Methodology** for the study design and limitations. **Export CSV** downloads the 17 held-out runs for all four methods.

To present on a different computer, run `python dashboard/export.py` and copy `outputs/AeroPINN.html`. This command also refreshes `dashboard/data.js` from the published `results/` files. The single-file version links to NASA for the original paper. The local dashboard links to the archived scan.

## Run locally

The [saved models](results/) work offline with the archived scans and pinned packages. Tested on Windows with Python 3.14.0, NumPy 2.4.6, SciPy 1.18.0, PyTorch 2.14.0+cpu and Matplotlib 3.11.2. To set up a separate environment in PowerShell, run

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

With that environment active, or using its Python executable in place of `python`, run

```powershell
python run.py predict --model-dir results --run 30 --compare
python -m unittest discover -s tests -v
python run.py all --config config.json --out outputs
python run.py predict --model-dir outputs --run 30 --compare
```

For held-out run 30 the PINN gives **72.35 m/s and 12.32 Hz**. The experiment recorded **71.78 m/s and 14.29 Hz**. The solver gives **33.30 m/s and 22.40 Hz**. The CLI also prints reduced frequency $k=\pi f c/U$, complex tip bending divided by chord and twist, phase, and the sample standard deviation across seeds.

Choose a run from the train, validation or test lists in [splits.json](results/splits.json). The CLI rejects other IDs and checks the input and model hashes. Without `--model-dir` it uses the latest local study if present, otherwise the included snapshot. Each full run creates a new [timestamped folder](outputs/README.md). `python pilot.py` reproduces only the original beam and source checks. `python validation.py` repeats the four-weight validation comparison separately.

## What these data support

The experiment used **one wing** with $GJ=198.59$ N·m². Its concentrated weights varied in mass, inertia, chordwise offset and spanwise station. A station along the span cannot replace a chordwise offset. A single stiffness cannot support learning a stiffness response. The CLI therefore takes a measured run ID. The [roadmap](ROADMAP.md) describes a different synthetic design box. No grid cases, planning errors, artificial labels or fabricated test points enter this study.

Of 96 runs, 58 give usable pairs under the [documented selection rules](data/README.md). Repeated weight/station combinations stay together, even at different fluid densities. The fixed split has 25 training, 16 validation and 17 test runs from 24, 14 and 15 configurations respectively. All are from the same apparatus. The data were visible during transcription. Held-out means excluded from training, normalization, checkpoint selection and model tuning.

The networks estimate speed and frequency **conditional on an observed flutter event**. They have no divergence classifier. Fluid density is the reported event condition and must be known. The bare wing appears only in the test split among eligible observations. Prediction there extrapolates in payload mass. No result establishes transfer to a different wing.

## Calculation and training

- [measurements.py](measurements.py) verifies SHA-256 digests, converts units and groups by weight and station. NumPy seed 2026 shuffles the groups in source order. Each split takes complete groups that fit the remaining budget.
- [physics.py](physics.py) uses the [trial shapes and strip loads](ROADMAP.md#physics-contract) with the measured wing and a concentrated mass. At station $u=y/L$, add $M_{11}=m_w\phi(u)^2$, $M_{12}=M_{21}=m_w x_w\phi(u)\psi(u)$ and $M_{22}=I_{w,EA}\psi(u)^2$ to the structural mass matrix. Both inertias refer to the elastic axis. Downward displacement, nose-up twist and aft mass offsets are positive. The diagonal structural damping fraction is **assumed** to be 1%. See [quasi-steady loads](https://flow.byu.edu/Aeroelasticity.jl/dev/models/aerodynamics/quasisteady/) and [section conventions](https://flow.byu.edu/Aeroelasticity.jl/dev/examples/section-stability/).
- [reference.py](reference.py) sweeps 0–160 m/s in 1 and 0.25 m/s steps for all 86 no-plate conditions. Brent refinement locates the first detected growth crossing. Growth at ±0.25 m/s verifies its direction. A critical frequency below 0.1 rad/s indicates divergence. The positive-imaginary eigenvector sets the phase convention. Very narrow unstable intervals could escape both sweeps.
- [train.py](train.py) scales five features using training extrema only. They are span fraction, payload/wing mass, that mass ratio times offset in semichords, payload/wing elastic-axis inertia and density. The bare wing has zero attachment features. IDW uses inverse squared distance to four neighbors because these inputs have no rectangular grid.
- The paired networks share two 32-unit tanh layers, initial weights, 2,000 full-batch Adam updates at 0.002, float64 arithmetic and one CPU thread. Seeds are 42–44. Outputs are $85e^s$ m/s, $18e^t$ Hz and $0.5(h_r+i h_i)$ for the dimensionless mode ratio. Only the PINN trains the mode outputs. The data loss sums squared speed and frequency errors scaled by 30 m/s and 8 Hz, averaged over 25 runs. The PINN adds the [normalized harmonic residual](ROADMAP.md#predict-a-neutral-mode-directly) at the same 25 measured conditions, weighted by 0.01.
- Every 50 updates, each run saves losses and competes on mean validation MAPE over both outputs. [Validation scores](results/validation.csv) averaged across seeds and outputs were 21.02%, 14.24%, 12.77% and 13.13% at weights 1, 0.1, 0.01 and 0.001. The lowest score set the frozen weight. This additional selection opportunity for the PINN and the small sample limit causal conclusions.
- [evaluate.py](evaluate.py) scores raw predictions, records unavailable cases and recomputes the complex residual from mean predictions. [report.py](report.py) generates four figures and the report. See [per-run errors](results/predictions.csv), [all solver classifications](results/cases.csv), [metrics](results/metrics.json) and [model selection](results/fits.json).

The first-mode approximation omits second bending, wake history, compressibility, tip effects and the aerodynamics of the weights. Reported seed variability measures training sensitivity only. The original [NACA TR 1390 beam check](data/README.md#naca-tr-1390) remains separate to avoid counting related observations twice.
