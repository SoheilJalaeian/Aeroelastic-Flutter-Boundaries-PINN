# Physics-Informed Neural Network for Aeroelastic Flutter Boundaries

> **Historical design proposal.** The completed [wind-tunnel study](README.md) uses published experimental runs. Its [decision record](STATUS.md) explains changes to this synthetic plan. Use the README for current commands and the [report](results/report.md) for measured results.

**One-day roadmap · 09:00–18:00 · One developer · CPU only**

By 18:00, a user should be able to enter a wing's torsional rigidity and mass offset, predict its first flutter speed and frequency, and compare the result with a direct eigenvalue calculation. The project also reports the relative amplitude and phase of bending and twist at flutter.

**Research question.** With only 25 labeled wings, does adding the coupled equations improve predictions over a neural network trained on the same labels? A small conventional interpolator provides a second check on whether the neural network adds value.

**Scope.** Complete a reproducible numerical study for a uniform cantilever with one bending coordinate, one torsion coordinate and quasi-steady strip aerodynamics. Use PyTorch for the physics-informed neural network (PINN). A harmonic ansatz turns the motion equations into a small algebraic residual, so the model can train directly in PyTorch without a separate PDE framework. Theodorsen aerodynamics, extra modes and independent experimental validation are outside today's deliverable.

[Day plan](#day-plan) · [Physics](#physics-contract) · [Training](#data-and-training) · [Evaluation](#evaluation-and-acceptance) · [Delivery](#delivery-checklist) · [Runnable pilot](#runnable-pilot)

## Day plan

The schedule includes eight hours of work, a 45-minute lunch and a 15-minute break. Start by running the [pilot](#runnable-pilot) as a single Python file. Turn its functions into the project modules as the day progresses.

| Local time | Work | Finish this block when… |
|---|---|---|
| 09:00–09:30 | Verify Python imports, run the pilot, save environment versions and put constants and seeds in `config.json`. | The center case reproduces and the network returns finite validation errors. |
| 09:30–10:45 | Extract the beam and aerodynamic matrices. Write tests for boundary conditions, units, mass positivity and force signs. | The independent zero-flow and zero-density checks pass. |
| 10:45–11:45 | Implement first-instability detection, refine roots, generate the design grid and save split IDs. | All 289 designs have a recorded status. The center and corner cases pass the finer sweep. |
| 11:45–12:30 | Implement the label-only network and bilinear interpolation. Record validation scores and timing. | Both baselines use exactly the same 25 labeled designs. |
| 12:30–13:15 | Lunch | Save the morning's data and code first. |
| 13:15–14:30 | Extract the PINN, log both losses, save the best validation checkpoint and inspect the predicted mode. | One seed reproduces the pilot's order of accuracy. Reloading the checkpoint reproduces its prediction. |
| 14:30–15:15 | Run three paired seeds. Diagnose failures using validation cases only. Freeze model choices and the evaluation script. | Both neural methods have three logged runs or a documented fallback. |
| 15:15–15:30 | Break | Leave model settings frozen. |
| 15:30–16:15 | Generate the independent test set, score all methods, check stability around predictions and export per-case errors. | Every test ID appears in the results, including failed cases. |
| 16:15–17:00 | Plot the boundary, stability crossing, errors and mode coupling. Write the results and limitations. | Each figure has labeled axes, units and a one-sentence interpretation. |
| 17:00–18:00 | Run the tests and full pipeline in a fresh output folder. Verify the CLI example, finish the README and use remaining time for fixes. | A repeat run produces the same splits, comparable metrics and a working prediction command. |

## Physics contract

### Wing family

All values are synthetic. The two inputs describe a rectangular half-wing. Hold geometry and the radius of gyration about the elastic axis fixed while varying the first mass moment and torsional rigidity independently.

| Quantity | Value or interval | Meaning |
|---|---:|---|
| $GJ$ | 50,000–110,000 N·m² | Torsional rigidity, input 1 |
| $x$ | 0.07–0.13 m | Center of mass aft of the elastic axis, input 2 |
| $L$, $c$ | 5 m, 1 m | Semispan and chord |
| $EI$ | 800,000 N·m² | Bending rigidity |
| $m$, $r$ | 100 kg/m, 0.28 m | Mass per span and radius of gyration |
| $\rho$, $a_0$ | 1.225 kg/m³, $2\pi$ rad⁻¹ | Air density and lift-curve slope |
| Elastic axis | 35% chord | Measured aft from the leading edge |
| $\zeta$ | 0.01 | Damping fraction for each uncoupled structural coordinate |

### Enforce the wing boundary conditions by construction

Use downward displacement $h$ and nose-up twist $\theta$ as positive. With span coordinate $u=y/L$, write

$$
h(y,t)=\phi(u)q_h(t),\qquad \theta(y,t)=\psi(u)q_\theta(t),
\qquad \phi(u)=\frac{u^2(6-4u+u^2)}{3},\quad \psi(u)=u(2-u).
$$

These trial functions satisfy the clamped root $h=h_y=\theta=0$ and the unloaded free tip $h_{yy}=h_{yyy}=\theta_y=0$. Test all six conditions and both unit tip values. The basis enforces them for every network output. No boundary penalty or time-domain initial condition is needed.

Project the linear Euler–Bernoulli bending and torsion equations onto these functions. Integrate over physical span $y$ and take derivatives with respect to $y$. Define $B=\int\phi^2dy$, $H=\int\phi\psi\,dy$, $T=\int\psi^2dy$, $J=\int\phi_{yy}^2dy$ and $P=\int\psi_y^2dy$, all from 0 to $L$. Then

$$
M_s=m\begin{bmatrix}B&xH\\xH&r^2T\end{bmatrix},\quad
K=\operatorname{diag}(EI\,J,GJ\,P),\quad
C_{ii}=2\zeta\sqrt{(M_s)_{ii}K_{ii}},\quad C_{ij}=0\ (i\ne j).
$$

### Couple the aerodynamics and locate the first instability

Use the circulatory and added-mass terms from [quasi-steady thin-airfoil theory](https://flow.byu.edu/Aeroelasticity.jl/dev/models/aerodynamics/quasisteady/) with the [plunge and pitch force convention](https://flow.byu.edu/Aeroelasticity.jl/dev/examples/section-stability/). For semichord $b=c/2$ and elastic-axis offset $a=-0.30$ in semichords from midchord, the circulatory lift per unit span is

$$
\ell_c=\pi\rho c\left[U^2\theta+U\dot h+Ub(1/2-a)\dot\theta\right].
$$

Lift acts upward. Its moment arm about the elastic axis is $e=b(1/2+a)$. The [pilot](#runnable-pilot) specifies the projected matrices including the noncirculatory force and moment. Keep every term on the left and use the same assembly routine for the solver and PINN.

$$
M\ddot q+(C+UD)\dot q+(K+U^2G)q=0,\qquad
M=M_s+M_a,\quad q=[q_h,q_\theta]^T.
$$

1. Build the first-order state matrix with upper blocks $[0,I]$ and lower blocks $[-M^{-1}(K+U^2G),-M^{-1}(C+UD)]$. Use linear solves. Check $M_s$ and $M$ are positive definite.
2. At 0–100 m/s in 1 m/s steps, compute all four eigenvalues. Track the largest real part $g(U)=\max_j\Re\lambda_j$. A stable start requires $g(0)<0$. Use the first negative-to-nonnegative bracket and refine with Brent's method to $10^{-6}$ m/s.
3. For the critical pair, set $U_f$ to the root and $f_f=|\Im\lambda|/(2\pi)$ in Hz. A nearly real critical root ($|\Im\lambda|<0.1$ rad/s) is a **divergence candidate**. Inspect it separately. Never skip an earlier static instability to report later flutter.
4. Confirm $g(U_f-0.25)<0<g(U_f+0.25)$ with speeds in m/s. Repeat the center and four corners at 0.25 m/s spacing. Investigate any change above 0.01 m/s. Record `unstable_at_start`, `no_crossing`, `divergence` or `ambiguous` separately from `flutter`. Never fill missing speeds with the sweep limit.

**Regression checks.** At zero density, $M_a,D,G$ must vanish and the spectrum must be independent of speed. At zero flow, retain $M_a$. At the center design, $GJ=80{,}000$ N·m² and $x=0.10$ m, expect **55.63905 m/s and 4.56473 Hz** within 0.001 in each unit. Check that $D_{11}>0$ and $G_{22}<0$. Test a synthetic real-root crossing and a stable sweep to exercise the non-flutter paths.

## Data and training

### Keep the evaluation independent

| Set | How to generate it | Permitted use |
|---|---|---|
| Design scan | Uniform 17 × 17 grid over both inputs, endpoints included | Check the domain and make reference maps. This grid was inspected during planning. |
| Training labels | Grid indices 0, 4, 8, 12, 16 on each axis, Cartesian product | 25 pairs of $U_f,f_f$ only. Keep mode ratios out of the loss. |
| Validation | Indices 2, 6, 10, 14 on each axis, Cartesian product | 16 designs for checkpoint selection and debugging |
| Physics points | 256 uniform continuous samples in the input box, plus the 25 anchors | Evaluate equations without additional labels. Save the coordinates. |
| Final test | 100 new continuous pairs using `numpy.random.default_rng(2026)` after settings freeze | One interpolation evaluation. Check for duplicates against all earlier inputs. |

Save `case_id, split, GJ_Nm2, x_m, status, U_mps, f_Hz, ratio_re, ratio_im, growth_below, growth_above` as CSV. Assign the other 248 grid points to `scan_only`. Pass only the training columns to the optimizer. Report the total solver calls separately from the number of labels used for training.

### Predict a neutral mode directly

Normalize the two inputs to $[-1,1]$ using the fixed design limits. Use two 32-unit tanh layers, four linear outputs $(s,t,h_r,h_i)$ and float64 arithmetic. Convert them to physical predictions as follows.

$$
\hat U=55\exp(0.35s),\qquad \hat f=4.5\exp(0.2t),\qquad
\eta=0.15(h_r+i h_i),\qquad \hat q=[c\eta,1]^T .
$$

Here $\eta$ is the complex tip bending-to-twist ratio divided by chord. Fixing twist to one sets a phase and scale and prevents the [trivial zero-mode solution](https://arxiv.org/abs/2203.00451). It assumes nonzero twist on the target branch. Check the reference eigenvectors before extending the domain.

Substitute $q(t)=\hat q\exp(i\omega t)$ with $\omega=2\pi\hat f$ into the projected equations. Normalize the two rows by their structural force and moment scales.

$$
r=\operatorname{diag}(cK_{11},K_{22})^{-1}
\left[K+\hat U^2G-\omega^2 M+i\omega(C+\hat U D)\right]\hat q .
$$

$$
\mathcal L=\underbrace{\operatorname{mean}_{281}\left(\|\Re r\|_2^2+\|\Im r\|_2^2\right)}_{\text{physics}}
+\underbrace{\operatorname{mean}_{25}\left[
\left(\frac{\hat U-U_f}{20\ \mathrm{m/s}}\right)^2+
\left(\frac{\hat f-f_f}{1\ \mathrm{Hz}}\right)^2\right]}_{\text{labels}} .
$$

The neutral-mode equations alone can admit multiple roots. The reference labels guide the network to the first crossing. Verify that choice with the full spectrum during evaluation. The PINN enforces the projected equations, so a small residual measures consistency with this two-coordinate model.

### Run the comparison

- Use full-batch Adam at 0.002 for 2,000 updates, one CPU thread, with seeds 42, 43 and 44. Save loss components every 50 steps and checkpoint the lowest average of speed and frequency validation MAPE. Save the normalization constants with the weights.
- For each seed, clone the initial network for the label-only run. Use the same prediction transforms, labels, optimizer, step count and checkpoint rule. Set the physics weight to zero. Score its speed and frequency only.
- Interpolate the same 5 × 5 label grid with `scipy.interpolate.RegularGridInterpolator` using linear interpolation. Report its errors alongside the two networks and time the direct eigenvalue solver as well.
- If time remains before the freeze, repeat both neural methods with the 3 × 3 subset at indices 0, 8 and 16. Keep validation fixed and recompute the physics mean over 265 points. This tests sensitivity to label count. A win at one budget alone cannot establish general data savings.

## Evaluation and acceptance

**Primary score.** For each method, report mean absolute percentage error (MAPE), 95th-percentile absolute percentage error, worst error and physical-unit mean absolute error for speed and frequency separately. Report each neural seed and the three-seed mean prediction. Identify the worst design by its inputs. Count invalid or missing predictions explicitly.

| Check on the 100 fresh cases | Target for the PINN ensemble |
|---|---|
| Coverage | 100 finite, positive speed and frequency predictions on 100 confirmed flutter cases |
| Speed and frequency | MAPE ≤ 2% and 95th-percentile error ≤ 5% for each output |
| Equation consistency | Median $\|r\|_2$ ≤ 0.01, computed again from the mean outputs including the complex mode |
| Stability around prediction | At least 95 cases satisfy $g(0.95\hat U)<0<g(1.05\hat U)$ with an oscillatory critical pair at the reference crossing |
| Reproducibility | Checkpoint reload changes either center prediction by less than $10^{-6}$ in its reported unit |

These are project targets. If a case has a different instability type, retain it, report the changed denominator and mark the coverage target missed. If a method misses a target, publish the measured result and its failure analysis. Keep the test set closed to further tuning.

**Interpret the outputs.** Plot $|\eta|$ and $\arg\eta$ in degrees against $GJ$ at the center mass offset. Overlay the direct solver's mode ratio using the eigenvalue with positive imaginary part. Report complex-ratio absolute error and wrap phase differences into ±180°. The mode ratio describes relative motion at onset. It does not predict post-flutter amplitude.

**Quantify sensitivity.** For each design, compute the sample standard deviation across the three PINN seeds for speed and frequency. Plot mean ± one standard deviation along the center slice. Describe the band as training variability. It does not cover aerodynamic model error or provide a calibrated probability of safety.

**Prepare four figures.**

1. Center-wing growth rates and frequencies versus airspeed for both mode pairs. Match adjacent eigenvalues by minimum distance and mark the first crossing.
2. Reference and PINN flutter-speed and frequency maps on identical scales, with labeled anchors overlaid.
3. Test errors by method for both outputs, plus the worst-case design and the three-seed spread.
4. Center-slice modal amplitude and phase with solver overlays, plus speed and frequency variability bands.

**Interpretation limits.** Both the labels and residual use the same reduced-order physics. This verifies numerical agreement within the chosen box. Quasi-steady flow omits wake history, which can shift the onset as illustrated in [this typical-section comparison](https://flow.byu.edu/Aeroelasticity.jl/dev/examples/section-stability/). Report the reduced frequency $k=\pi f_f c/U_f$ alongside the predictions. Avoid flight-clearance, extrapolation or experimental-accuracy claims. If independent cases already exist, compare only those with compatible geometry, inertia, damping and units in a separate table. For a later unsteady comparison, use [Theodorsen's NACA Report 496](https://ntrs.nasa.gov/citations/19930090935).

## Protect the deadline

| Decision time | Trigger | Response |
|---|---|---|
| 11:45 | Missing or real-root crossing at the center | Stop label generation. Check displacement signs, moment arm, added mass, span derivatives and Hz conversion against the pilot. Keep failed cases in the log. |
| 14:30 | Low residual but poor validation speed | Check the selected branch and both row scales. Try one 250-step label warm-up followed by the full loss. Give the label-only comparison the same total updates. |
| 15:15 | Too little time for three seeds | Drop the 9-label extension first. If only one paired seed completes, label the result exploratory and omit the variability band. |
| 16:15 | Test target missed | Preserve the frozen result, examine the worst design and state which target failed. Do not replace raw predictions with solver-corrected values. |
| 17:00 | Plotting or packaging delayed | Use static SVG plots or a simple HTML report from the CSV files. Keep the rerun, tests, model checkpoint and numerical comparison. |

## Delivery checklist

The names below define the project to build during the day. The embedded pilot is the starting implementation.

- [ ] `README.md`, `config.json` and `requirements.txt` document the assumptions, units, Python version, dependencies, seeds and commands.
- [ ] `physics.py`, `reference.py`, `train.py`, `evaluate.py` and `run.py` separate shared matrix assembly, labels, training, scoring and orchestration.
- [ ] `tests/test_physics.py` covers the six boundary conditions, matrix checks, zero-density limit, center regression, instability classification and split separation.
- [ ] `outputs/` contains case and prediction CSVs, loss histories, split IDs, saved models, `metrics.json`, four figures and a short `report.md`.
- [ ] The report answers whether physics helped at the same label budget, which baseline won, where errors peaked and what would require independent validation.
- [ ] The prediction command rejects inputs outside the declared box and prints speed in m/s, frequency in Hz, mode ratio and optional solver comparison.

Implement and verify these commands by the final hour.

```powershell
python -m unittest discover -s tests
python run.py all --config config.json --out outputs
python run.py predict --model-dir outputs --gj 80000 --x 0.10 --compare
```

## Runnable pilot

Copy this block into `pilot.py` and run `python pilot.py`. It needs NumPy, SciPy and PyTorch. The pilot intentionally stops after a single validation run. The schedule adds persistent outputs, robust error handling, baselines, independent testing and reporting.

**Observed planning run.** On the local CPU with Python 3.14.0, NumPy 2.4.6, SciPy 1.18.0 and PyTorch 2.14.0+cpu, all 289 grid designs had an oscillatory crossing in the scan. Speeds ranged from 38.21 to 76.28 m/s and frequencies from 3.54 to 5.59 Hz. With seed 42 and 25 labeled designs, the last update gave **0.105% speed MAPE and 0.042% frequency MAPE** on the 16 validation designs. The 100-case test and comparative study remain separate deliverables.

```python
import numpy as np
import torch
from scipy.optimize import brentq

# SI units. The bending and twist shapes are normalized to one at the tip.
L, c, m, r, EI, rho = 5.0, 1.0, 100.0, 0.28, 8e5, 1.225
b, a = c / 2, -0.30
e, d = b * (0.5 + a), b * (0.5 - a)
u, w = np.polynomial.legendre.leggauss(10)
u, w = (u + 1) / 2, w * L / 2
phi, psi = u**2 * (6 - 4*u + u**2) / 3, u * (2 - u)
B, H, T = w @ phi**2, w @ (phi*psi), w @ psi**2
J = w @ (4*(1-u)**2 / L**2)**2
P = w @ (2*(1-u) / L)**2

# All aerodynamic terms are on the left of the motion equation.
A, F = np.pi*rho*b**2, np.pi*rho*c
Ma = A * np.array([[B, -a*b*H], [-a*b*H, b**2*(1/8 + a*a)*T]])
D = F * np.array([[B, d*H], [-e*H, -e*d*T]])
D += A * np.array([[0, H], [0, (b-e)*T]])
G = F * np.array([[0, H], [0, -e*T]])

def matrices(p):
    gj, x = 80000 + 30000*p[0], 0.10 + 0.03*p[1]
    Ms = m * np.array([[B, x*H], [x*H, r*r*T]])
    K = np.diag([EI*J, gj*P])
    C = 0.02 * np.diag(np.sqrt(Ms.diagonal()*K.diagonal()))
    return Ms + Ma, K, C

def reference(p):
    M, K, C = matrices(p)
    def roots(v):
        lower = -np.linalg.solve(M, np.hstack([K + v*v*G, C + v*D]))
        return np.linalg.eigvals(np.vstack([np.eye(2, 4, k=2), lower]))
    def growth(v):
        return roots(v).real.max()
    g = np.array([growth(v) for v in range(101)])
    crossings = np.flatnonzero((g[:-1] < 0) & (g[1:] >= 0))
    if g[0] >= 0 or len(crossings) == 0:
        raise ValueError("Check initial stability and search interval")
    i = crossings[0]
    v = brentq(growth, i, i+1)
    z = roots(v)
    omega = abs(z[z.real.argmax()].imag)
    if omega < 0.1 or not growth(v-0.25) < 0 < growth(v+0.25):
        raise ValueError("Inspect divergence or ambiguous crossing")
    W = K + v*v*G - omega**2*M + 1j*omega*(C + v*D)
    ratio = -W[0, 1] / (c*W[0, 0])
    return v, omega/(2*np.pi), ratio.real, ratio.imag

grid = np.linspace(-1, 1, 17)
Y = np.array([[reference((i, j)) for j in grid] for i in grid])
print("Center [m/s, Hz, Re, Im]", Y[8, 8])
print("Min and max [m/s, Hz]", Y[:, :, :2].min((0, 1)), Y[:, :, :2].max((0, 1)))
np.testing.assert_allclose(Y[8, 8, :2], [55.63905, 4.56473], atol=1e-4)

torch.set_num_threads(1)
torch.set_default_dtype(torch.float64)
torch.manual_seed(42)
axis = torch.tensor(grid)
X = torch.cartesian_prod(axis, axis)
ids = torch.arange(len(X)).reshape(17, 17)
train = ids[::4, ::4].flatten()
val = ids[2::4, 2::4].flatten()
targets = torch.tensor(Y.reshape(-1, 4))[:, :2]
points = torch.cat([X[train], 2*torch.rand(256, 2)-1])
M, K, C = torch.tensor(np.stack([matrices(p) for p in points.numpy()])).unbind(1)
Dt, Gt = torch.tensor(D), torch.tensor(G)
net = torch.nn.Sequential(
    torch.nn.Linear(2, 32), torch.nn.Tanh(),
    torch.nn.Linear(32, 32), torch.nn.Tanh(), torch.nn.Linear(32, 4)
)

def predict(p):
    s, t, h, j = net(p).unbind(1)
    return 55*torch.exp(0.35*s), 4.5*torch.exp(0.2*t), 0.15*h, 0.15*j

optimizer = torch.optim.Adam(net.parameters(), lr=0.002)
for step in range(2000):
    optimizer.zero_grad()
    v, f, h, j = predict(points)
    U, omega = v[:, None, None], 2*np.pi*f[:, None, None]
    R = K + U**2*Gt - omega**2*M
    I = omega*(C + U*Dt)
    qr = torch.stack([c*h, torch.ones_like(h)], 1).unsqueeze(-1)
    qi = torch.stack([c*j, torch.zeros_like(j)], 1).unsqueeze(-1)
    scale = K.diagonal(dim1=1, dim2=2) * torch.tensor([c, 1.0])
    real = (R @ qr - I @ qi).squeeze(-1) / scale
    imag = (R @ qi + I @ qr).squeeze(-1) / scale
    physics = (real.square() + imag.square()).sum(1).mean()
    pred = torch.stack([v, f], 1)[:len(train)]
    data = ((pred - targets[train]) / torch.tensor([20., 1.])).square().sum(1).mean()
    (physics + data).backward()
    optimizer.step()

with torch.no_grad():
    estimate = torch.stack(predict(X[val])[:2], 1)
    print("Validation MAPE (%) [speed, frequency]",
          100 * (estimate / targets[val] - 1).abs().mean(0).numpy())
```
