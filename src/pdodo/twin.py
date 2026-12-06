# SPDX-License-Identifier: Apache-2.0
"""Personalising the twin from noisy wrist-sensor symptom readings.

The starter fits the two personal parameters by least squares on log scale.
The funded project replaces this with Bayesian inference (PyMC/NumPyro).
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from .cohort import Patient, dose_times
from .pkpd import TIME_GRID, PDParams, symptom_score

SENSOR_NOISE = 0.1


def simulate_sensor(patient: Patient, days: int, rng: np.random.Generator) -> np.ndarray:
    """Noisy symptom readings every 5 min for `days` days (rows = days)."""
    clean = symptom_score(TIME_GRID, dose_times(patient.schedule), patient.params)
    return clean[None, :] + rng.normal(0, SENSOR_NOISE, (days, TIME_GRID.size))


def fit_twin(readings: np.ndarray, schedule: int) -> PDParams:
    doses = dose_times(schedule)
    y = readings.mean(axis=0)

    def resid(theta):
        return symptom_score(TIME_GRID, doses, PDParams(*np.exp(theta))) - y

    sol = least_squares(resid, x0=np.log([0.8, 0.2]), bounds=(np.log([0.05, 0.01]), np.log([5.0, 2.0])))
    return PDParams(*map(float, np.exp(sol.x)))
