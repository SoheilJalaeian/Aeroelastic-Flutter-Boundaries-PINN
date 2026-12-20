"""First detected loss of stability in a finite airspeed sweep."""

from dataclasses import dataclass
from math import pi

import numpy as np
from scipy.optimize import brentq, linear_sum_assignment


@dataclass(frozen=True)
class Crossing:
    status: str
    speed: float | None = None
    frequency: float | None = None
    ratio: complex | None = None
    below: float | None = None
    above: float | None = None


def state_matrix(system, speed):
    """Scalar or vector speeds. Solve for accelerations without forming M inverse."""
    U = np.asarray(speed)[..., None, None]
    terms = np.concatenate([system.K + U**2 * system.G, system.C + U * system.D], axis=-1)
    lower = -np.linalg.solve(system.M, terms)
    upper = np.broadcast_to(np.eye(2, 4, k=2), lower.shape)
    return np.concatenate([upper, lower], axis=-2)


def growth(system, speed):
    return np.linalg.eigvals(state_matrix(system, speed)).real.max(axis=-1)


def first_crossing(system, chord, max_speed_mps, step_mps):
    if not 0 < step_mps <= max_speed_mps or not np.isfinite(max_speed_mps):
        raise ValueError("Invalid sweep range")
    speeds = np.append(np.arange(0., max_speed_mps, step_mps), max_speed_mps)
    rates = growth(system, speeds)
    if not np.isfinite(rates).all():
        return Crossing("ambiguous")
    if rates[0] >= 0:
        return Crossing("unstable_at_start")
    indices = np.flatnonzero(rates >= 0)
    if not len(indices):
        return Crossing("no_crossing")
    j = indices[0]
    U = brentq(lambda v: growth(system, v), speeds[j-1], speeds[j], xtol=1e-9)
    below, above = growth(system, [max(0., U - .25), U + .25])
    values, vectors = np.linalg.eig(state_matrix(system, U))
    critical = np.flatnonzero((values.real >= values.real.max() - 1e-7) & (values.imag >= 0))
    result = dict(speed=U, below=below, above=above)
    if len(critical) != 1 or not below < 0 < above:
        return Crossing("ambiguous", **result)
    i = critical[0]
    if values[i].imag < .1:
        return Crossing("divergence", **result)
    h, twist = vectors[:2, i]
    if abs(twist) < 1e-10:
        return Crossing("ambiguous", **result)
    return Crossing("flutter", frequency=values[i].imag / (2*pi),
                    ratio=h / (chord * twist), **result)


def branches(system, speeds):
    """Minimum summed distance assignment of adjacent spectra for plotting."""
    roots = np.linalg.eigvals(state_matrix(system, speeds))
    roots[0] = roots[0, np.argsort(roots[0].imag)]
    for i in range(1, len(roots)):
        distances = abs(roots[i-1, :, None] - roots[i, None, :])
        _, order = linear_sum_assignment(distances)
        roots[i] = roots[i, order]
    return roots
