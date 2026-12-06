# SPDX-License-Identifier: Apache-2.0
"""The person-held privacy odometer.

Leakage is measured as multiplicative Bayes leakage (min-entropy leakage):
how many times more likely a recipient is to guess the secret dose schedule
in one try after seeing the releases than before. For one release through
channel C, every prior pi satisfies

    V(pi | C) <= V(pi) * ML(C),   ML(C) = sum_y max_s C[s, y]

(the multiplicative Bayes capacity), and capacities multiply under parallel
composition of releases about the same secret. So the odometer keeps, per
recipient, the running sum of log2 ML over everything sent to them, and its
bound on the recipient's guessing chance is

    min(1, V(prior) * 2 ** total_bits).

Reference: Alvim, Chatzikokolakis, McIver, Morgan, Palamidessi, Smith,
"The Science of Quantitative Information Flow", Springer 2020.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def capacity_bits(P: np.ndarray) -> float:
    """log2 of the multiplicative Bayes capacity of channel P[s, y]."""
    return float(np.log2(P.max(axis=0).sum()))


def posterior_vulnerability(prior: np.ndarray, P: np.ndarray) -> float:
    """Exact one-try guessing chance after one release, for a given prior."""
    return float((prior[:, None] * P).max(axis=0).sum())


@dataclass
class Recipient:
    name: str
    prior: np.ndarray  # recipient's prior over schedules
    budget_bits: float = float("inf")  # lifetime budget set by the person
    spent_bits: float = 0.0
    releases: int = 0

    @property
    def prior_vulnerability(self) -> float:
        return float(self.prior.max())

    def bound(self) -> float:
        return min(1.0, self.prior_vulnerability * 2.0**self.spent_bits)


@dataclass
class Odometer:
    recipients: dict[str, Recipient] = field(default_factory=dict)

    def add(self, r: Recipient) -> None:
        self.recipients[r.name] = r

    def would_exceed(self, name: str, P: np.ndarray) -> bool:
        r = self.recipients[name]
        return r.spent_bits + capacity_bits(P) > r.budget_bits

    def record(self, name: str, P: np.ndarray) -> float:
        """Record one release through channel P to `name`; return new total."""
        if self.would_exceed(name, P):
            raise PermissionError(f"release to {name} would exceed its lifetime budget")
        r = self.recipients[name]
        r.spent_bits += capacity_bits(P)
        r.releases += 1
        return r.spent_bits

    def collusion_bits(self) -> float:
        """Upper bound if every recipient pooled what they received."""
        return sum(r.spent_bits for r in self.recipients.values())
