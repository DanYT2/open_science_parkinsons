# SPDX-License-Identifier: Apache-2.0
"""Attacks that try to beat the odometer's bound.

The starter has one attacker: a Bayesian maximum a posteriori (MAP) guesser
that knows the person's twin, the sharing policy and its own prior. Given a
channel and a prior this is the optimal one-try attacker, so if anything can
beat the bound, it can. The funded project adds a machine-learning attacker
that does not know the twin.
"""

from __future__ import annotations

import numpy as np


def output_index(bits: np.ndarray) -> np.ndarray:
    """Column of each released bit-vector in the channel from release.channel."""
    m = bits.shape[-1]
    return bits @ (1 << np.arange(m - 1, -1, -1))


def map_guess(prior: np.ndarray, P: np.ndarray, observed: np.ndarray) -> int:
    """Guess the schedule from `observed` releases (rows = days)."""
    cols = output_index(np.atleast_2d(observed))
    with np.errstate(divide="ignore"):
        logpost = np.log(prior) + np.log(P[:, cols]).sum(axis=1)
    return int(np.argmax(logpost))
