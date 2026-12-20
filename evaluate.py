"""Score raw predictions against tunnel measurements. Solver checks are separate."""

from collections import Counter

import numpy as np

from physics import reduced_frequency, residual
from reference import growth


def phase_delta_deg(a, b):
    return float((np.angle(a, deg=True) - np.angle(b, deg=True) + 180) % 360 - 180)


def case_score(run, method, estimate, wing, system, crossing, spread=None):
    valid = estimate is not None and np.isfinite(estimate).all() and min(estimate[:2]) > 0
    row = dict(run=run.run, method=method, weight=run.weight, station_m=run.condition.station_m,
               rho_kg_m3=run.condition.rho_kg_m3, observed_U_mps=run.speed_mps,
               observed_f_Hz=run.frequency_Hz, solver_status=crossing.status,
               valid=bool(valid), U_mps=None, f_Hz=None, k=None, U_ape_pct=None, f_ape_pct=None,
               U_abs_mps=None, f_abs_Hz=None, U_sd_mps=None, f_sd_Hz=None, ratio_re=None,
               ratio_im=None, residual_norm=None, ratio_abs_error=None, phase_error_deg=None,
               growth_95=None, growth_105=None, bracket=False)
    if not valid:
        return row
    U, f = estimate[:2]
    gu, gv = growth(system, [.95 * U, 1.05 * U])
    row.update(U_mps=U, f_Hz=f, k=reduced_frequency(U, f, wing.chord_m),
               U_ape_pct=100 * abs(U / run.speed_mps - 1),
               f_ape_pct=100 * abs(f / run.frequency_Hz - 1),
               U_abs_mps=abs(U - run.speed_mps), f_abs_Hz=abs(f - run.frequency_Hz),
               growth_95=gu, growth_105=gv,
               bracket=bool(crossing.status == "flutter" and gu < 0 < gv
                            and .95 * U <= crossing.speed <= 1.05 * U))
    if spread is not None:
        row.update(U_sd_mps=spread[0], f_sd_Hz=spread[1])
    if len(estimate) == 4:
        ratio = complex(*estimate[2:])
        row.update(ratio_re=ratio.real, ratio_im=ratio.imag,
                   residual_norm=float(np.linalg.norm(residual(system, wing.chord_m, U, f, ratio))))
        if crossing.ratio is not None:
            row.update(ratio_abs_error=abs(ratio - crossing.ratio),
                       phase_error_deg=phase_delta_deg(ratio, crossing.ratio) if ratio else None)
    return row


def summarize(rows):
    good = [r for r in rows if r["valid"]]
    result = dict(total=len(rows), valid=len(good), invalid=len(rows)-len(good),
                  brackets=sum(r["bracket"] for r in good))
    if not good:
        return result
    for key, units in [("U", "mps"), ("f", "Hz")]:
        ape = np.array([r[f"{key}_ape_pct"] for r in good])
        worst = good[ape.argmax()]
        result[key] = dict(mape_pct=ape.mean(), p95_pct=np.percentile(ape, 95),
                           worst_pct=ape.max(), mae=np.mean([r[f"{key}_abs_{units}"] for r in good]),
                           worst={k: worst[k] for k in ("run", "weight", "station_m", "rho_kg_m3")})
    for key in ("residual_norm", "ratio_abs_error", "phase_error_deg", "U_sd_mps", "f_sd_Hz"):
        values = [abs(r[key]) for r in good if r[key] is not None]
        if values:
            result[key] = dict(count=len(values), median_abs=np.median(values), mean_abs=np.mean(values))
    return result


def evaluate(test, wing, systems, crossings, predictions, spreads):
    rows, metrics = [], {}
    for method, batch in predictions.items():
        cases = [case_score(r, method, pred, wing, systems[r.run], crossings[r.run],
                            spreads[method][i] if method in spreads else None)
                 for i, (r, pred) in enumerate(zip(test, batch, strict=True))]
        rows.extend(cases)
        metrics[method] = summarize(cases)
    return rows, metrics


def targets(metrics, fits):
    p = metrics["pinn"]
    return {
        "100_measured_runs": p["total"] >= 100,
        "all_available_valid": p["total"] == p["valid"],
        "speed_mape_and_p95": bool("U" in p and p["U"]["mape_pct"] <= 2 and p["U"]["p95_pct"] <= 5),
        "frequency_mape_and_p95": bool("f" in p and p["f"]["mape_pct"] <= 2 and p["f"]["p95_pct"] <= 5),
        "median_residual": bool("residual_norm" in p and p["residual_norm"]["median_abs"] <= .01),
        "95_brackets": p["brackets"] >= 95,
        "checkpoint_reload": all(fit["reload_max_abs"] < 1e-6 for fit in fits.values()),
    }


def classification(runs, crossings):
    """Count each observed status against the direct solver, including disagreements."""
    return {label: dict(Counter(crossings[r.run].status for r in runs
                                if not r.plate and r.status == label))
            for label in sorted({r.status for r in runs if not r.plate})}
