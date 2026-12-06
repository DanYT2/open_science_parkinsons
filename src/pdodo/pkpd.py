# SPDX-License-Identifier: Apache-2.0
"""Levodopa PK/PD model.

Oral levodopa is modelled as a gut -> plasma -> effect-site chain with
first-order rates ka (absorption), ke (elimination) and ke0 (effect-site
equilibration). The effect-site concentration after a unit dose at time 0 is

    Ce(t) = ka * ke0 * sum_i exp(-l_i t) / prod_{j != i} (l_j - l_i),
    l = (ka, ke, ke0),

which is the exact solution of the linear ODE system. Symptom severity
(0 = none, 1 = untreated) follows a sigmoid Emax model:

    score = 1 - emax * Ce^h / (ec50^h + Ce^h).

Concentrations are in dose-normalised units, so ec50 is relative to a unit
dose. PK rates are fixed population values; ke0 and ec50 are personal.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

KA = 1.5  # 1/h, population absorption rate
KE = 0.7  # 1/h, population elimination rate (half-life ~1 h)
EMAX = 0.9
HILL = 4.0
OFF_THRESHOLD = 0.5  # score above this counts as "off"

DAY_START, DAY_END, DT = 6.0, 22.0, 5.0 / 60.0  # hours
TIME_GRID = np.arange(DAY_START, DAY_END, DT)


@dataclass(frozen=True)
class PDParams:
    """Personal pharmacodynamic parameters (the twin's personal part)."""

    ke0: float  # 1/h
    ec50: float  # dose-normalised concentration


def _distinct(ke0: float) -> float:
    """Nudge ke0 away from ka/ke so the analytic formula stays defined."""
    for r in (KA, KE):
        if abs(ke0 - r) < 1e-3:
            ke0 = r + 1e-3
    return ke0


def effect_concentration(
    times: np.ndarray, dose_times: np.ndarray, ke0: float
) -> np.ndarray:
    """Effect-site concentration at `times` for unit doses at `dose_times`."""
    ke0 = _distinct(ke0)
    lam = np.array([KA, KE, ke0])
    coef = np.array(
        [1.0 / np.prod([lam[j] - lam[i] for j in range(3) if j != i]) for i in range(3)]
    )
    tau = times[:, None] - np.asarray(dose_times)[None, :]
    pos = tau > 0
    tau = np.where(pos, tau, 0.0)
    terms = sum(coef[i] * np.exp(-lam[i] * tau) for i in range(3))
    return (KA * ke0 * np.where(pos, terms, 0.0)).sum(axis=1)


def symptom_score(times: np.ndarray, dose_times: np.ndarray, p: PDParams) -> np.ndarray:
    ce = np.clip(effect_concentration(times, dose_times, p.ke0), 0.0, None)
    ch = ce**HILL
    return 1.0 - EMAX * ch / (p.ec50**HILL + ch)


def hourly_off_flags(dose_times: np.ndarray, p: PDParams, hours=range(8, 20)) -> np.ndarray:
    """1 if the person is "off" for most of each clock hour in `hours`."""
    score = symptom_score(TIME_GRID, dose_times, p)
    off = score > OFF_THRESHOLD
    return np.array(
        [off[(TIME_GRID >= h) & (TIME_GRID < h + 1)].mean() > 0.5 for h in hours],
        dtype=np.int8,
    )
