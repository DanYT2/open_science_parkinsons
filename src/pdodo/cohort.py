# SPDX-License-Identifier: Apache-2.0
"""Synthetic patients and the secret they protect: their dose schedule."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .pkpd import PDParams

FIRST_DOSE = np.arange(6.0, 9.01, 0.25)  # 13 options, 06:00-09:00
INTERVAL = np.arange(3.0, 5.01, 0.5)  # 5 options, 3-5 h
N_DOSES = 4

# Every candidate schedule, indexed 0..64. Index = secret.
SCHEDULES = [(t0, iv) for iv in INTERVAL for t0 in FIRST_DOSE]


def dose_times(schedule_index: int) -> np.ndarray:
    t0, iv = SCHEDULES[schedule_index]
    return t0 + iv * np.arange(N_DOSES)


@dataclass(frozen=True)
class Patient:
    pid: int
    params: PDParams  # true personal parameters
    schedule: int  # true secret


def make_cohort(n: int, seed: int = 0) -> list[Patient]:
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        params = PDParams(
            ke0=float(np.exp(rng.normal(np.log(0.8), 0.3))),
            ec50=float(np.exp(rng.normal(np.log(0.2), 0.25))),
        )
        out.append(Patient(i, params, int(rng.integers(len(SCHEDULES)))))
    return out
