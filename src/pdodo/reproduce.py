# SPDX-License-Identifier: Apache-2.0
"""Rebuild every result in results/ from synthetic patients: `make reproduce`.

Deciding experiment (starter scale): for each synthetic patient we fit a
twin, share its daily forecasts under a policy, and let the optimal MAP
attacker guess the dose schedule after 1-14 days. The claim is refuted if
the attacker's success rate exceeds the odometer's bound beyond sampling
error.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .attack import map_guess  # noqa: E402
from .cohort import SCHEDULES, dose_times, make_cohort  # noqa: E402
from .odometer import capacity_bits, posterior_vulnerability  # noqa: E402
from .pkpd import hourly_off_flags  # noqa: E402
from .release import Policy, channel, coarsen, forecast_matrix, release  # noqa: E402
from .twin import fit_twin, simulate_sensor  # noqa: E402

N_PATIENTS, TRIALS, MAX_DAYS, SEED = 200, 5, 14, 2027
POLICIES = [Policy(1, 0.10), Policy(1, 0.25), Policy(2, 0.25), Policy(3, 0.35)]
DAYS = np.arange(1, MAX_DAYS + 1)


def recipient_prior(kind: str, schedule: int) -> np.ndarray:
    """'vendor' knows nothing; 'carer' knows the prescribed dose interval."""
    if kind == "vendor":
        return np.full(len(SCHEDULES), 1 / len(SCHEDULES))
    iv = SCHEDULES[schedule][1]
    mask = np.array([s[1] == iv for s in SCHEDULES], dtype=float)
    return mask / mask.sum()


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return c - h, c + h


def main(out: Path = Path("results")) -> int:
    out.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    cohort = make_cohort(N_PATIENTS, seed=SEED)
    twins = [fit_twin(simulate_sensor(p, 7, rng), p.schedule) for p in cohort]

    rows, violations = [], 0
    curves = {}
    for pol in POLICIES:
        for kind in ("carer", "vendor"):
            succ = np.zeros(MAX_DAYS, dtype=int)
            bound = np.zeros(MAX_DAYS)
            acc_twin, acc_true, caps = [], [], []
            for pat, twin in zip(cohort, twins):
                _, P = channel(twin, pol)
                prior = recipient_prior(kind, pat.schedule)
                cap = capacity_bits(P)
                caps.append(cap)
                # Single-release check: exact leakage never exceeds capacity.
                assert posterior_vulnerability(prior, P) <= prior.max() * 2**cap + 1e-12
                bound += np.minimum(1.0, prior.max() * 2.0 ** (cap * DAYS))
                twin_bits = forecast_matrix(twin, pol)[pat.schedule]
                true_bits = coarsen(hourly_off_flags(dose_times(pat.schedule), pat.params), pol.block_hours)
                for _ in range(TRIALS):
                    obs = np.array([release(twin_bits, pol, rng) for _ in range(MAX_DAYS)])
                    acc_twin.append((obs == twin_bits).mean())
                    acc_true.append((obs == true_bits).mean())
                    for d in DAYS:
                        succ[d - 1] += map_guess(prior, P, obs[:d]) == pat.schedule
            n = N_PATIENTS * TRIALS
            bound /= N_PATIENTS
            curves[(pol, kind)] = (succ / n, bound)
            for d in DAYS:
                lo, hi = wilson(int(succ[d - 1]), n)
                viol = lo > bound[d - 1]
                violations += viol
                rows.append(
                    dict(policy=pol.label, recipient=kind, days=int(d),
                         attack_success=round(succ[d - 1] / n, 4), ci_low=round(lo, 4), ci_high=round(hi, 4),
                         odometer_bound=round(bound[d - 1], 4), violated=bool(viol),
                         bits_per_release=round(float(np.mean(caps)), 3),
                         accuracy_vs_twin=round(float(np.mean(acc_twin)), 3),
                         accuracy_vs_true=round(float(np.mean(acc_true)), 3)))

    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, len(POLICIES), figsize=(4 * len(POLICIES), 3.4), sharey=True)
    for ax, pol in zip(axes, POLICIES):
        for kind, color in (("carer", "#1f6feb"), ("vendor", "#d1242f")):
            s, b = curves[(pol, kind)]
            ax.plot(DAYS, b, "--", color=color, label=f"{kind}: odometer bound")
            ax.plot(DAYS, s, "o-", ms=3, color=color, label=f"{kind}: MAP attack")
        ax.set_title(pol.label, fontsize=10)
        ax.set_xlabel("days of shared forecasts")
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("chance of guessing the dose schedule")
    axes[0].legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "bound_vs_attack.png", dpi=150)

    print(f"{'policy':<22}{'recipient':<9}{'bits/day':>9}{'acc':>7}{'day1 atk/bound':>18}{'day14 atk/bound':>18}")
    for pol in POLICIES:
        for kind in ("carer", "vendor"):
            r1 = next(r for r in rows if r["policy"] == pol.label and r["recipient"] == kind and r["days"] == 1)
            r14 = next(r for r in rows if r["policy"] == pol.label and r["recipient"] == kind and r["days"] == MAX_DAYS)
            print(f"{pol.label:<22}{kind:<9}{r1['bits_per_release']:>9}{r1['accuracy_vs_true']:>7}"
                  f"{r1['attack_success']:>9}/{r1['odometer_bound']:<8}{r14['attack_success']:>9}/{r14['odometer_bound']:<8}")
    print(f"\nBound violations (95% Wilson lower bound above odometer bound): {violations}")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
