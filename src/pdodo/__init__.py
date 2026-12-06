# SPDX-License-Identifier: Apache-2.0
"""pdodo: a person-held privacy odometer for a Parkinson's digital twin.

Modules
-------
pkpd      levodopa pharmacokinetic/pharmacodynamic model (analytic)
cohort    synthetic patients and candidate dose schedules (the secret)
twin      fitting a patient's personal parameters from noisy sensor data
release   sharing policies that turn twin forecasts into released outputs
odometer  per-recipient leakage accounting (multiplicative Bayes capacity)
attack    Bayesian (MAP) attacker used to test the odometer's bound
"""

__version__ = "0.1.0"
