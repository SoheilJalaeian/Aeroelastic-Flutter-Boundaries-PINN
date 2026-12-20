# Aeroelastic flutter boundaries with physics-informed neural networks

**Stage 0 · Reproducible inputs and beam checks**  
[Current snapshot and checklist](STATUS.md) · [Source notes](data/README.md) · [Research roadmap](ROADMAP.md)

The eventual study asks whether adding the coupled bending and torsion equations improves predictions of first flutter speed and frequency at a fixed label budget. Stage 0 checks the data and structural calculations that this study will need. It does not produce flutter predictions.

The roadmap specifies a synthetic wing family. The project requires traceable physical data, so the included pilot uses a published cantilever experiment and an analytical beam check. The roadmap's grid, center values and reported network errors are excluded from the results here.

## Run it

From the project root in PowerShell, using the existing environment with the required packages installed, run

```powershell
python -m unittest discover -s tests -v
python pilot.py
```

For a separate environment on Windows, use

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe pilot.py --config config.json --out outputs/stage0
```

The verified environment used Python 3.14.0, NumPy 2.4.6, SciPy 1.18.0 and PyTorch 2.14.0+cpu on Windows. The checks use float64 and one PyTorch CPU thread. The source files are included for offline runs. Each successful pilot writes a new [timestamped results folder](outputs/README.md).

## What the pilot verifies

1. **Source integrity and units.** [NACA Report 1390, Tables III and IV](data/raw/naca-tr-1390.pdf#page=7) supplies wing properties and 11 experimental records. The loader verifies SHA-256 hashes before converting to SI. It retains the reported exceptions and computes reduced frequency only for single, unambiguous pairs.
2. **Boundary conditions.** PyTorch differentiates the roadmap's bending and twist shapes with respect to span. The test covers the three clamped-root conditions, three free-tip conditions and two unit tip values.
3. **Physical span integration.** NumPy Gauss–Legendre quadrature is checked against exact polynomial integrals. For span $L$, the expected values are $B=104L/405$, $H=37L/105$, $T=8L/15$, $J=16/(5L^3)$ and $P=4/(3L)$.
4. **Bending frequency.** SciPy solves $1+\cos(\beta)\cosh(\beta)=0$ for the first positive root. The uniform Euler–Bernoulli beam gives $f_1=\beta^2\sqrt{EI/m}/(2\pi L^2)$, where $m$ is mass per length. The one-shape Rayleigh estimate is $\sqrt{EI J/(m B)}/(2\pi)$. See [MIT Mechanics and Materials II, equations 7.11–7.12](https://ocw.mit.edu/courses/2-002-mechanics-and-materials-ii-spring-2004/9aebe9fc6669d928aa716a5033cc9c9f_lab_1_s04.pdf#page=10).

The bending check isolates an undamped uniform beam in vacuum, omitting the attached mass, torsion and airflow. Its frequencies quantify a structural approximation. They cannot be compared directly with experimental flutter frequencies or used for flight clearance.

## Where to work

| File | Purpose |
|---|---|
| [config.json](config.json) | Active integration settings, CPU thread count and input hashes. The separate `planned_only` section reserves training seeds 42–44 and test seed 2026. Stage 0 draws no random samples. |
| [measurements.py](measurements.py) | Read the verified transcriptions and preserve the source footnotes. |
| [physics.py](physics.py) | Trial shapes, physical-span integrals, bending frequencies and reduced frequency. |
| [pilot.py](pilot.py) | Run the checks and save reproducibility records. |
| [tests/](tests/) | Source, unit, analytical and repeat-run regression tests. |
| [STATUS.md](STATUS.md) | Record decisions, evidence, open work and dated milestones. |

The next data task is to identify measured cases with documented torsional rigidity $GJ$ (N·m²) and chordwise mass offset $x$ (m aft of the elastic axis). The NACA experiment changes the **spanwise** position of a concentrated mass. Treating that position as $x$ would change the physical problem.
