"""Figures and report for the measured TN 1594 study."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from reference import branches

INK, TEAL, ORANGE, GREY = "#152e49", "#00867c", "#c75323", "#667788"


def canvas(title, subtitle, rows=1, cols=2, height=4.6):
    fig, axes = plt.subplots(rows, cols, figsize=(11, height))
    fig.subplots_adjust(left=.09, right=.97, bottom=.15, top=1-.98/height, wspace=.25, hspace=.48)
    fig.text(.04, 1-.32/height, title, fontsize=16, weight="bold", color=INK)
    fig.text(.04, 1-.60/height, subtitle, fontsize=10, color=GREY)
    for ax in axes.flat:
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["bottom", "left"]].set_color("#b9c6cc")
        ax.grid(axis="y", color="#e3ebee")
        ax.set_axisbelow(True)
        ax.tick_params(colors=INK, labelsize=9)
    return fig, axes


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.png", dpi=160, facecolor="white")
    plt.close(fig)


def spectrum(folder, run, system, crossing):
    fig, axes = canvas(f"01   |   Stability of run {run.run}",
                       "Positive growth means instability. The dashed line marks the tunnel speed. The dot marks the measured frequency.")
    speeds = np.linspace(0, max(90, 1.1 * run.speed_mps, 1.2 * (crossing.speed or 0)), 401)
    roots = branches(system, speeds)
    for index, color in zip([2, 3], [TEAL, INK]):
        axes[0].plot(speeds, roots[:, index].real, color=color, label=f"Pair {index-1}")
        # Once a conjugate pair splits into two real roots both growth rates matter.
        partner = roots[:, 3-index]
        axes[0].plot(speeds, np.where(partner.imag == 0, partner.real, np.nan), color=color)
        axes[1].plot(speeds, abs(roots[:, index].imag) / (2*np.pi), color=color)
    axes[0].axhline(0, color=GREY, lw=1)
    for ax, y in zip(axes, ["Growth rate (1/s)", "Frequency (Hz)"]):
        ax.set(xlabel="True airspeed (m/s)", ylabel=y)
        if crossing.speed is not None:
            ax.axvline(crossing.speed, color=ORANGE, label="Model onset", lw=1.6)
        ax.axvline(run.speed_mps, color=GREY, ls="--", label="Tunnel speed")
    axes[0].legend(frameon=True, facecolor="white", edgecolor="none", framealpha=1,
                   fontsize=8, loc="upper left")
    axes[1].scatter(run.speed_mps, run.frequency_Hz, color=ORANGE, zorder=4)
    save(fig, folder, "stability")


def parity(folder, eligible, splits, direct, mean):
    fig, axes = canvas("02   |   Predictions against measured flutter",
                       "Each point is one run. The diagonal indicates agreement. Solver points require an oscillatory crossing.",
                       height=5.4)
    for j, ax in enumerate(axes):
        y = np.array([r.speed_mps if j == 0 else r.frequency_Hz for r in eligible])
        ref = [direct[r.run] for r in eligible]
        z = np.array([(a.speed if j == 0 else a.frequency) if a.ratio is not None else np.nan for a in ref])
        high = 1.08 * np.nanmax([y, mean[:, j], z])
        ax.plot([0, high], [0, high], color=GREY, lw=1, ls="--")
        ax.scatter(y, z, marker="x", s=21, color="#9cabb4", label="Solver")
        for split, color, marker in [("train", INK, "o"), ("validation", TEAL, "^"), ("test", ORANGE, "D")]:
            mask = np.array([splits[r.run] == split for r in eligible])
            ax.scatter(y[mask], mean[mask, j], s=24, c=color, marker=marker,
                       label="PINN " + split, alpha=.82)
        what = ["speed (m/s)", "frequency (Hz)"][j]
        ax.set(xlabel="Measured " + what, ylabel="Predicted " + what, xlim=(0, high), ylim=(0, high))
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, folder, "parity")


def errors(folder, rows, metrics):
    fig, axes = canvas("03   |   Held-out absolute errors",
                       "Dots show individual runs. Bars show medians. Open circles show MAPE for each neural network seed.",
                       height=5)
    for key, ax, title in zip(["U", "f"], axes, ["Speed", "Frequency"]):
        for i, (method, color) in enumerate(zip(["pinn", "labels", "idw", "solver"], [TEAL, INK, GREY, ORANGE])):
            values = sorted(r[key+"_ape_pct"] for r in rows if r["method"] == method and r["valid"])
            if not values:
                continue
            ax.scatter(i + np.linspace(-.12,.12,len(values)), values, color=color, alpha=.68, s=16)
            ax.hlines(np.median(values), i-.24, i+.24, color=color, lw=3)
            seeds = [score[key]["mape_pct"] for name, score in metrics.items()
                     if name.startswith(method+"_") and key in score]
            if seeds:
                ax.scatter(np.full(len(seeds), i+.23), seeds, facecolors="none", edgecolors=color, s=30)
        worst = metrics["pinn"][key]
        ax.set(ylabel=title+" error (%)", xlim=(-.5,3.5), ylim=(0,None))
        ax.set_xticks(range(4), ["PINN", "Labels", "IDW", "Solver"])
        ax.set_title(f"Largest PINN error   /   run {worst['worst']['run']}   {worst['worst_pct']:.1f}%",
                     fontsize=10, color=INK)
    save(fig, folder, "errors")


def modes(folder, eligible, direct, mean, sd):
    idx = sorted([i for i,r in enumerate(eligible) if r.weight == "5"],
                 key=lambda i: eligible[i].condition.station_m)
    runs = [eligible[i] for i in idx]
    x = np.array([r.condition.station_m for r in runs])
    ratios = np.array([direct[r.run].ratio if direct[r.run].ratio is not None else complex(np.nan)
                       for r in runs])
    pred = mean[idx, 2] + 1j * mean[idx, 3]
    fig, axes = canvas("04   |   Weight 5 along the span",
                       "Each station uses its recorded density. Shading shows one sample SD across seeds. Lines connect measured stations.",
                       rows=2, height=7.6)
    for i, (ax, label) in enumerate(zip(axes[0], ["Speed (m/s)", "Frequency (Hz)"])):
        observed = [r.speed_mps if i == 0 else r.frequency_Hz for r in runs]
        y, err = mean[idx, i], sd[idx, i]
        ax.fill_between(x, y-err, y+err, color=TEAL, alpha=.2)
        ax.plot(x, y, ".-", color=TEAL, label="PINN")
        ax.scatter(x, observed, color=ORANGE, label="Tunnel", s=22)
        ax.set_ylabel(label)
    for ax, func, label in zip(axes[1], [np.abs, lambda z: np.angle(z, deg=True)],
                               ["Tip ratio magnitude", "Phase (degrees)"]):
        ax.plot(x, func(pred), ".-", color=TEAL, label="PINN")
        ax.plot(x, func(ratios), ".--", color=INK, label="Solver")
        ax.set(xlabel="Station from root (m)", ylabel=label)
    for ax in axes.flat:
        ax.legend(frameon=False, fontsize=8)
    save(fig, folder, "modes")


def publish(folder, cfg, eligible, splits, systems, direct, mean, sd, rows, result):
    demo = next(r for r in eligible if r.run == 31)
    spectrum(folder, demo, systems[demo.run], direct[demo.run])
    parity(folder, eligible, splits, direct, mean)
    errors(folder, rows, result["test"])
    modes(folder, eligible, direct, mean, sd)
    metrics, counts = result["test"], result["counts"]
    p, base = metrics["pinn"], metrics["labels"]
    table = []
    for name, score in metrics.items():
        if not score["valid"]:
            table.append(f"| {name} | 0 | — | — | — | — | — | — | — | — |")
            continue
        u, f = score["U"], score["f"]
        table.append(f"| {name} | {score['valid']} | {u['mape_pct']:.2f} | {u['p95_pct']:.2f} | "
                     f"{u['worst_pct']:.2f} | {u['mae']:.2f} | {f['mape_pct']:.2f} | "
                     f"{f['p95_pct']:.2f} | {f['worst_pct']:.2f} | {f['mae']:.2f} |")
    lines, grouped = [], []
    names = {"labels": "Label-only network", "pinn": "PINN", "idw": "Inverse-distance weighting"}
    for method, label in names.items():
        groups = {}
        for row in rows:
            if row["method"] == method and row["valid"]:
                group = (row["weight"], row["station_m"])
                groups.setdefault(group, []).append([row["U_ape_pct"], row["f_ape_pct"]])
        u, f = np.mean([np.mean(group, axis=0) for group in groups.values()], axis=0)
        grouped.append(f"| {label} | {u:.2f}% | {f:.2f}% |")
    for key, what in [("U", "speed"), ("f", "frequency")]:
        diff = p[key]["mape_pct"] - base[key]["mape_pct"]
        best = min(("labels", "pinn", "idw"), key=lambda m: metrics[m][key]["mape_pct"])
        worst = p[key]["worst"]
        station = f"{worst['station_m']:.4f} m" if worst["station_m"] is not None else "bare wing"
        location = f"weight {worst['weight']} at {station}" if worst["station_m"] is not None else station
        lines.append(f"- **{names[best]}** had the lowest {what} MAPE. Adding physics "
                     f"changed the neural MAPE by **{diff:+.2f} percentage points**. The largest "
                     f"PINN {what} error occurred on run {worst['run']} ({location}, density {worst['rho_kg_m3']:.3f} kg/m³).")
    checks = "\n".join(f"- [{'x' if ok else ' '}] `{name}`" for name, ok in result["targets"].items())
    diag = result["classification"]
    mode = p.get("ratio_abs_error")
    mode_note = (f"Across {mode['count']} paired modes, mean absolute complex error was "
                 f"{mode['mean_abs']:.3f} and mean wrapped absolute phase error was "
                 f"{p['phase_error_deg']['mean_abs']:.1f}°." if mode else "No paired modes.")
    rep = f"""# Flutter on a cantilever with attached weights

Run `{folder.name}` · [Run records](cases.csv) · [Held-out scores](predictions.csv) · [Metrics](metrics.json)

## Did physics help?

{chr(10).join(lines)}

The comparison uses **{counts['train']} training, {counts['validation']} validation and {counts['test']} held-out runs** on a single wing.
The test set covers {result['groups']['test']} distinct weight/station configurations. Each run has equal weight.
These are retrospective results on a public table reviewed during transcription. They cannot establish performance on another wing.

## Errors against wind-tunnel observations

MAPE, 95th percentile and maximum are absolute percentage errors. MAE uses the units in the header.
Unsuffixed neural rows average predictions across seeds before scoring. IDW uses four neighbors.
The direct solver is scored only for its oscillatory first crossings. Compare coverage before comparing errors.

| Method | Valid | U MAPE | U p95 | U max | MAE m/s | f MAPE | f p95 | f max | MAE Hz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

![Test error distributions](errors.png)

The direct solver has the largest errors on both outputs. Each seed circle is one MAPE over all valid cases.

### Sensitivity to repeated configurations

Three held-out runs used the bare wing. As a secondary check after scoring, average errors within each
weight/station group first, then give each group equal weight. The primary scores above remain unchanged.

| Method | Speed MAPE | Frequency MAPE |
|---|---:|---:|
{chr(10).join(grouped)}

## Experiment and calculation

[Runyan and Sewall, NACA TN 1594](https://ntrs.nasa.gov/citations/19930082244), Tables I–II, supply the weight properties, true speeds,
densities and frequencies. Of 96 runs, {counts['end_plate']} end-plate tests, {counts['divergence']} other divergence reports,
{counts['ambiguous']} ambiguous events and {counts['missing_frequency']} incomplete pair were set aside.
The neural networks and IDW estimate speed and frequency conditional on flutter. They cannot decide whether flutter occurs.

The two-coordinate solver uses one bending shape, one twist shape, quasi-steady strip loads and assumed
{cfg['solver']['damping_fraction']*100:g}% damping. Across the {len(eligible)} eligible runs it classified
{diag['flutter'].get('flutter',0)} as flutter and {diag['flutter'].get('divergence',0)} as divergence.
It identified divergence on {diag['divergence'].get('divergence',0)} of {counts['divergence']} reported no-plate divergence runs.
The {result['solver_calls']} coarse and fine sweeps had {len(result['sweep_disagreements'])} disagreements in status or onset exceeding 0.01 m/s.
One bending shape cannot represent observed second-bending events. Wake history, compressibility, finite-span flow and
attachment aerodynamics are omitted. Density is a measured tunnel condition at the event. No Mach number or indicated speed enters training.

![Run 31 growth and frequency](stability.png)

For run 31 the first calculated instability is {direct[31].status} at {direct[31].speed:.2f} m/s.
The tunnel recorded {demo.speed_mps:.2f} m/s. Numerical refinement cannot resolve that model discrepancy.

![Measured versus predicted](parity.png)

The gray crosses show a tendency for the solver to underestimate speed and overestimate frequency.
Training and validation points give context only. The bare wing was absent from training. Its predictions
extend beyond the training range in payload mass, which may contribute to the speed errors.

## Mode interpretation and checks

The PINN used residual weight {cfg['study']['physics_weight']:g} at the training inputs only.
Median normalized residual was {p['residual_norm']['median_abs']:.4f}.
For {p['brackets']}/{p['total']} predictions, speeds 5% either side bracketed a solver flutter crossing with the correct growth signs.
{mode_note} The solver is the comparator for these diagnostics. The table supplies no measured complex tip ratios.

![Weight 5 slice](modes.png)

The upper bands describe training variability and omit measurement and model uncertainty.
The large mismatch in the lower panels and the residual make the mode estimates unreliable.
They describe relative motion for unit twist and give no post-onset amplitude.

### Original targets

{checks}

Unchecked criteria are unmet. The original 100-case targets exceed the available test sample.
The split and checkpoint rule were fixed before test scoring. See [freeze record](freeze.json),
[fit summaries](fits.json) and [training histories](losses.csv). Matplotlib {matplotlib.__version__} rendered the figures.

This is a research comparison only. Independent tests with measured damping, mode shapes, replicated onset
uncertainties and varying torsional rigidity would be needed to assess generalization. Do not use for flight clearance.
"""
    (folder / "report.md").write_text(rep, encoding="utf-8")
