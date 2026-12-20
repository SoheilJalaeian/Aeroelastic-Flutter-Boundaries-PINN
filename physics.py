"""Uniform cantilever with an eccentric attached mass and quasi-steady strip loads."""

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


class Matrices(NamedTuple):
    Ms: np.ndarray
    Ma: np.ndarray
    K: np.ndarray
    C: np.ndarray
    D: np.ndarray
    G: np.ndarray

    @property
    def M(self):
        return self.Ms + self.Ma


def matrices(wing, condition, damping_fraction, order=10):
    """Downward bending and nose-up twist. All aerodynamic terms are on the left."""
    L, c = wing.span_m, wing.chord_m
    B, H, T, J, P = span_integrals(L, order)
    mass, offset = condition.payload_kg, condition.offset_m or 0.
    inertia, rho = condition.inertia_EA_kgm2, condition.rho_kg_m3
    u = (condition.station_m or 0.) / L
    if not all(isfinite(v) for v in (mass, offset, inertia, rho, u, damping_fraction)):
        raise ValueError("Nonfinite condition")
    if (not 0 <= u <= 1 or min(mass, rho, damping_fraction) < 0 or inertia < mass * offset**2
            or (mass and (condition.station_m is None or condition.offset_m is None))):
        raise ValueError("Invalid station, inertia, mass, density or damping")
    phi, psi = shapes(u)
    m = wing.mass_kg / L
    coupling = m * wing.cg_offset_m * H + mass * offset * phi * psi
    # Both inertias are already about the elastic axis. No second parallel-axis shift.
    Ms = np.array([[m * B + mass * phi**2, coupling],
                   [coupling, wing.inertia_EA_kgm2 / L * T + inertia * psi**2]])
    K = np.diag([wing.EI_Nm2 * J, wing.GJ_Nm2 * P])
    C = 2 * damping_fraction * np.diag(np.sqrt(Ms.diagonal() * K.diagonal()))
    b, a = c / 2, 2 * wing.ea_fraction - 1
    e, d = b * (.5 + a), b * (.5 - a)
    A, F = pi * rho * b**2, pi * rho * c
    Ma = A * np.array([[B, -a*b*H], [-a*b*H, b**2 * (1/8 + a*a) * T]])
    D = F * np.array([[B, d*H], [-e*H, -e*d*T]]) + A * np.array([[0, H], [0, (b-e)*T]])
    G = F * np.array([[0, H], [0, -e*T]])
    np.linalg.cholesky(Ms)
    np.linalg.cholesky(Ms + Ma)
    return Matrices(Ms, Ma, K, C, D, G)


def residual(system, chord, speed, frequency, ratio):
    """Independent complex check of the two normalized harmonic balance rows."""
    omega = 2 * pi * frequency
    W = (system.K + speed**2 * system.G - omega**2 * system.M
         + 1j * omega * (system.C + speed * system.D))
    return W @ [chord * ratio, 1.] / (system.K.diagonal() * [chord, 1.])
