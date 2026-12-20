"""Uniform cantilever checks. No aerodynamic or experimental fit is involved."""

from math import cos, cosh, isfinite, pi, sqrt
from typing import NamedTuple

import numpy as np
from scipy.optimize import brentq


class Integrals(NamedTuple):
    B_m: float
    H_m: float
    T_m: float
    J_per_m3: float
    P_per_m: float


def shapes(u):
    """Tip-normalized bending and twist at dimensionless span u = y / L."""
    return u**2 * (6 - 4 * u + u**2) / 3, u * (2 - u)


def span_integrals(span_m, order):
    """Gauss-Legendre integration in physical span, with derivatives in y."""
    if not isfinite(span_m) or span_m <= 0:
        raise ValueError("Span must be finite and positive")
    if order < 5:
        raise ValueError("At least five nodes are needed for the degree-eight integrand")
    nodes, weights = np.polynomial.legendre.leggauss(order)
    u = (nodes + 1) / 2
    dy = weights * span_m / 2
    phi, psi = shapes(u)
    phi_yy = 4 * (1 - u)**2 / span_m**2
    psi_y = 2 * (1 - u) / span_m
    return Integrals(dy @ phi**2, dy @ (phi * psi), dy @ psi**2,
                     dy @ phi_yy**2, dy @ psi_y**2)


def bending_check(span_m, EI_Nm2, mass_kg_per_m, integrals):
    """Compare a single Rayleigh trial function with the uniform beam solution."""
    if not all(isfinite(v) and v > 0 for v in (span_m, EI_Nm2, mass_kg_per_m)):
        raise ValueError("Span, rigidity and line mass must be finite and positive")
    beta = brentq(lambda z: 1 + cos(z) * cosh(z), pi / 2, pi)
    scale = sqrt(EI_Nm2 / mass_kg_per_m) / (2 * pi)
    exact = scale * beta**2 / span_m**2
    rayleigh = scale * sqrt(integrals.J_per_m3 / integrals.B_m)
    return {
        "first_dimensionless_root": beta,
        "analytical_Hz": exact,
        "rayleigh_Hz": rayleigh,
        "relative_difference_pct": 100 * (rayleigh / exact - 1),
    }


def reduced_frequency(speed_mps, frequency_Hz, chord_m):
    """k = omega * semichord / U."""
    if not all(isfinite(v) and v > 0 for v in (speed_mps, frequency_Hz, chord_m)):
        raise ValueError("Speed, frequency and chord must be finite and positive")
    return pi * frequency_Hz * chord_m / speed_mps
