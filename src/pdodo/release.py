# SPDX-License-Identifier: Apache-2.0
"""Sharing policies: what leaves the person's device each day.

A release is the twin's daily "off" forecast for 08:00-20:00, coarsened into
blocks of `block_hours` (a block is "off" if any hour in it is) and then
randomised: each released bit is flipped with probability `flip`.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

from .cohort import SCHEDULES, dose_times
from .pkpd import PDParams, hourly_off_flags


@dataclass(frozen=True)
class Policy:
    block_hours: int = 1
    flip: float = 0.1

    @property
    def label(self) -> str:
        return f"{self.block_hours} h blocks, {self.flip:.0%} flips"


def coarsen(flags: np.ndarray, block_hours: int) -> np.ndarray:
    return flags.reshape(-1, block_hours).max(axis=1)


def forecast_matrix(twin: PDParams, policy: Policy) -> np.ndarray:
    """Noise-free released bits for every candidate schedule (rows)."""
    return np.array(
        [coarsen(hourly_off_flags(dose_times(s), twin), policy.block_hours) for s in range(len(SCHEDULES))]
    )


def channel(twin: PDParams, policy: Policy) -> tuple[np.ndarray, np.ndarray]:
    """Return (outputs, P) with P[s, y] = P(release y | schedule s)."""
    f = forecast_matrix(twin, policy)
    m = f.shape[1]
    ys = np.array(list(product([0, 1], repeat=m)), dtype=np.int8)
    diff = (f[:, None, :] != ys[None, :, :]).sum(axis=2)
    p = policy.flip
    return ys, (p**diff) * ((1 - p) ** (m - diff))


def release(true_bits: np.ndarray, policy: Policy, rng: np.random.Generator) -> np.ndarray:
    flips = rng.random(true_bits.shape) < policy.flip
    return np.where(flips, 1 - true_bits, true_bits).astype(np.int8)
