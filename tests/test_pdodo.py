# SPDX-License-Identifier: Apache-2.0
import numpy as np
import pytest

from pdodo.attack import map_guess, output_index
from pdodo.cohort import SCHEDULES, dose_times, make_cohort
from pdodo.odometer import Odometer, Recipient, capacity_bits, posterior_vulnerability
from pdodo.pkpd import KA, KE, PDParams, effect_concentration
from pdodo.release import Policy, channel, forecast_matrix
from pdodo.twin import fit_twin, simulate_sensor


def test_analytic_pkpd_matches_euler():
    ke0, dt = 0.8, 1e-4
    t = np.arange(0, 10, dt)
    gut, c, ce = 1.0, 0.0, 0.0
    out = np.empty_like(t)
    for i in range(t.size):
        out[i] = ce
        gut, c, ce = gut - KA * gut * dt, c + (KA * gut - KE * c) * dt, ce + ke0 * (c - ce) * dt
    exact = effect_concentration(t, np.array([0.0]), ke0)
    assert np.max(np.abs(exact[1:] - out[1:])) < 1e-3


def test_channel_rows_are_distributions_and_index_matches():
    twin = make_cohort(1, seed=1)[0].params
    for pol in (Policy(1, 0.1), Policy(3, 0.3)):
        ys, P = channel(twin, pol)
        assert np.allclose(P.sum(axis=1), 1.0)
        assert np.array_equal(output_index(ys), np.arange(len(ys)))
        assert P.shape == (len(SCHEDULES), 2 ** (12 // pol.block_hours))


def test_capacity_extremes():
    assert capacity_bits(np.eye(8)) == pytest.approx(3.0)
    assert capacity_bits(np.full((8, 4), 0.25)) == pytest.approx(0.0)


def test_leakage_never_exceeds_capacity_for_random_channels_and_priors():
    rng = np.random.default_rng(0)
    for _ in range(200):
        P = rng.dirichlet(np.ones(6), size=5)
        prior = rng.dirichlet(np.ones(5))
        assert posterior_vulnerability(prior, P) <= prior.max() * 2 ** capacity_bits(P) + 1e-12


def test_odometer_accumulates_and_blocks_over_budget():
    od = Odometer()
    od.add(Recipient("carer", np.full(4, 0.25), budget_bits=2.5))
    P = np.eye(2).repeat(2, axis=0)  # 1 bit per release
    assert od.record("carer", P) == pytest.approx(1.0)
    assert od.record("carer", P) == pytest.approx(2.0)
    with pytest.raises(PermissionError):
        od.record("carer", P)
    assert od.recipients["carer"].bound() == pytest.approx(1.0)


def test_noise_free_map_attack_recovers_distinguishable_schedule():
    twin = make_cohort(1, seed=3)[0].params
    pol = Policy(1, 1e-6)
    ys, P = channel(twin, pol)
    f = forecast_matrix(twin, pol)
    prior = np.full(len(SCHEDULES), 1 / len(SCHEDULES))
    s = 10
    guess = map_guess(prior, P, f[s])
    assert np.array_equal(f[guess], f[s])


def test_twin_fit_recovers_parameters():
    rng = np.random.default_rng(0)
    p = make_cohort(1, seed=5)[0]
    fit = fit_twin(simulate_sensor(p, 7, rng), p.schedule)
    assert fit.ke0 == pytest.approx(p.params.ke0, rel=0.2)
    assert fit.ec50 == pytest.approx(p.params.ec50, rel=0.1)
