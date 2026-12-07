<!-- SPDX-License-Identifier: Apache-2.0 -->
# Parkinson's Disease Privacy Odometer

A person-held privacy odometer for a Parkinson's digital twin.

When a person shares their twin's forecasts ("you are likely to be *off*
between 14:00 and 15:00"), each release says something about **when they take
levodopa**. The odometer, run on the person's own device, keeps a running
total per recipient of how much more likely that recipient is to guess the
dose schedule. It can also block releases that would go over a lifetime
budget the person sets.

Everything here runs on **synthetic patients only**. No personal data is
included or needed.

## Contents

- [Quick start](#quick-start)
- [Requirements](#requirements)
- [Setup option 1: uv (recommended)](#setup-option-1-uv-recommended)
- [Setup option 2: pip and venv](#setup-option-2-pip-and-venv)
- [Reproducing the results](#reproducing-the-results)
- [Running the tests](#running-the-tests)
- [Linting](#linting)
- [Using the odometer from Python](#using-the-odometer-from-python)
- [What it does](#what-it-does)
- [Starter results](#starter-results)
- [Project layout](#project-layout)
- [Troubleshooting](#troubleshooting)
- [Roadmap (funded project)](#roadmap-funded-project)
- [Licence](#licence)

## Quick start

With [uv](https://docs.astral.sh/uv/) installed:

```bash
git clone https://github.com/DanYT2/open_science_parkinsons.git
cd open_science_parkinsons
uv sync                              # Python 3.13 + pinned dependencies in .venv
uv run python -m pdodo.reproduce     # rebuild results/ (~25 s)
uv run pytest -q                     # unit tests
```

Without uv, see [Setup option 2](#setup-option-2-pip-and-venv).

## Requirements

| Requirement | Version | Notes |
| --- | --- | --- |
| Python | **3.13 or newer** | Set by `requires-python` in `pyproject.toml`; `.python-version` pins 3.13. |
| uv (recommended) | recent (tested with 0.13.4) | Can also install Python 3.13 for you. |
| pip (alternative) | 25.1 or newer | Needed only for `pip install --group dev`; older pip works if you install the dev tools by name. |
| OS | macOS, Linux, Windows | Pure Python with NumPy/SciPy/Matplotlib wheels; no compiler needed. |

Runtime dependencies, pinned in `uv.lock` (results were produced with these
versions on Python 3.13):

| Package | Locked version | Used for |
| --- | --- | --- |
| `numpy` | 2.5.5 | channels, priors, simulation |
| `scipy` | 1.18.1 | least-squares twin fitting |
| `matplotlib` | 3.11.2 | `results/bound_vs_attack.png` |

Development dependencies (`[dependency-groups] dev`): `pytest` (tests) and
`ruff` (linting and formatting).

## Setup option 1: uv (recommended)

uv reads `pyproject.toml` and `uv.lock`, so you get exactly the dependency
versions the results were produced with, in a project-local `.venv`, in one
command.

### 1. Install uv

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# or with Homebrew / pipx
brew install uv
pipx install uv
```

Check it with `uv --version`.

### 2. Get the code

```bash
git clone https://github.com/DanYT2/open_science_parkinsons.git
cd open_science_parkinsons
```

### 3. Create the environment

```bash
uv sync
```

This command:

- downloads Python 3.13 if no matching interpreter is found (per `.python-version`);
- creates `.venv/` in the project directory;
- installs the runtime **and** dev dependencies at the versions in `uv.lock`;
- installs the project itself in editable mode, so changes to `src/` take effect immediately.

Useful variants:

```bash
uv sync --locked         # fail if uv.lock is out of date with pyproject.toml (use in CI / for exact reproduction)
uv sync --no-dev         # runtime dependencies only (no pytest/ruff)
uv sync --reinstall      # rebuild the environment from scratch
```

### 4. Run things

`uv run` runs a command inside the project environment and syncs it first if
needed. You never have to activate the venv:

```bash
uv run python -m pdodo.reproduce   # rebuild results/
uv run pytest -q                   # tests
uv run ruff check src tests        # lint
uv run python                      # interactive shell with pdodo importable
```

If you prefer an activated shell:

```bash
source .venv/bin/activate          # macOS / Linux
.venv\Scripts\activate             # Windows
python -m pdodo.reproduce
deactivate
```

### 5. Managing dependencies

```bash
uv add pandas                 # add a runtime dependency (updates pyproject.toml and uv.lock)
uv add --dev mypy             # add a dev-only dependency
uv remove pandas              # remove one
uv lock --upgrade             # upgrade everything allowed by pyproject.toml
uv lock --upgrade-package numpy
```

After any dependency change, regenerate the pip lock file and commit all
three files (`pyproject.toml`, `uv.lock`, `requirements.lock`) so uv and pip
users get the same environment:

```bash
uv export --format requirements-txt --no-hashes --no-emit-project -o requirements.lock
```

## Setup option 2: pip and venv

Use this if you cannot install uv. You need Python 3.13+ on your `PATH`
(`python3 --version`); install it from [python.org](https://www.python.org/downloads/),
Homebrew (`brew install python@3.13`), your Linux package manager, or `pyenv`.

### 1. Get the code

```bash
git clone https://github.com/DanYT2/open_science_parkinsons.git
cd open_science_parkinsons
```

### 2. Create and activate a virtual environment

```bash
# macOS / Linux
python3.13 -m venv .venv
source .venv/bin/activate

# Windows (PowerShell)
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
```

Your prompt should now start with `(.venv)`. Upgrade pip:

```bash
python -m pip install --upgrade pip
```

### 3. Install the project

```bash
pip install -e .            # project (editable) + numpy, scipy, matplotlib
pip install --group dev     # pytest + ruff (pip 25.1+)
```

On older pip, install the dev tools directly with `pip install pytest ruff`.

pip fetches the `uv_build` build backend automatically to build the project.
You do not need uv installed for this. Editable mode (`-e`) is best while
working on the code; a regular `pip install .` also works and installs both
`pdodo` and `open_science_parkinsons`.

### 4. (Optional) Match the locked versions exactly

`pip install -e .` resolves the newest versions allowed by `pyproject.toml`
(for example `numpy>=2.5.5`), which may be newer than those used for the
published results. `requirements.lock` holds the exact versions from
`uv.lock` (runtime and dev tools), so install from it instead of step 3's
first two commands:

```bash
pip install -r requirements.lock   # numpy, scipy, matplotlib, pytest, ruff at locked versions
pip install --no-deps -e .         # the project itself, without re-resolving dependencies
```

### 5. Run things

With the venv activated:

```bash
python -m pdodo.reproduce   # rebuild results/
python -m pytest -q         # tests
ruff check src tests        # lint
```

### Makefile shortcuts

The `Makefile` wraps the pip workflow:

```bash
make reproduce   # create .venv if missing, install from requirements.lock, rebuild results/
make test        # run the tests in the same .venv
make clean       # delete .venv and results/
```

You don't need to activate anything first. `make` creates the venv with
`python3` by default; if that isn't 3.13+, run `make reproduce PY=python3.13`.
If `.venv/` already exists (for example one made by `uv sync`), `make` skips
the install and uses it as is.

## Reproducing the results

```bash
uv run python -m pdodo.reproduce   # or: python -m pdodo.reproduce in an activated venv
```

The deciding experiment, at starter scale: for each of 200 synthetic patients
(5 trials each) the script fits a twin from 7 days of simulated sensor data,
releases its daily forecasts under each of four sharing policies, and lets the
optimal MAP attacker guess the dose schedule after 1 to 14 days. The claim is
refuted if the attacker's success rate exceeds the odometer's bound beyond
sampling error, judged by the lower end of a 95% Wilson interval.

- **Run time:** about 25 s on a recent laptop (single core).
- **Seed:** fixed (`SEED = 2027` in `src/pdodo/reproduce.py`).
- **Exit code:** `0` if there are no bound violations, `1` otherwise, so it can gate CI.
- **Overwrites** `results/summary.csv` and `results/bound_vs_attack.png`.

The console output summarises day 1 and day 14 per policy and recipient:

```text
policy                recipient bits/day    acc    day1 atk/bound   day14 atk/bound
1 h blocks, 10% flips carer        3.346  0.899    0.349/0.7439      0.435/1.0
1 h blocks, 10% flips vendor       3.346  0.901    0.224/0.2008      0.319/1.0
...
Bound violations (95% Wilson lower bound above odometer bound): 0
```

### Columns of `results/summary.csv`

One row per policy x recipient x number of days (4 x 2 x 14 = 112 rows).

| Column | Meaning |
| --- | --- |
| `policy` | block size and flip probability, e.g. `2 h blocks, 25% flips` |
| `recipient` | `vendor` (uniform prior over 65 schedules) or `carer` (knows the dose interval) |
| `days` | number of daily releases seen by the recipient (1-14) |
| `attack_success` | fraction of the 1,000 patient-trials where the MAP attacker guessed the exact schedule |
| `ci_low`, `ci_high` | 95% Wilson interval for `attack_success` |
| `odometer_bound` | the odometer's bound on the guessing chance, averaged over patients |
| `violated` | `True` if `ci_low > odometer_bound` |
| `bits_per_release` | mean multiplicative Bayes capacity of one release, in bits |
| `accuracy_vs_twin` | share of released bits equal to the twin's noise-free forecast |
| `accuracy_vs_true` | share of released bits equal to the patient's true off status |

### Exactness across machines

The seed is fixed, but different platforms, BLAS builds or library versions
can break exact ties in the attacker's argmax differently. Expect occasional
differences of about ±0.001 in `attack_success` (a single patient-trial out
of 1,000). The conclusions, including zero violations, do not change. For the
closest match use `uv sync --locked` on Python 3.13.

## Running the tests

```bash
uv run pytest -q            # uv
python -m pytest -q         # pip, venv activated
```

The tests in `tests/test_pdodo.py` (7 tests, a few seconds) check, among other
things, that the analytic PK/PD solution matches an Euler integration of the
ODEs, that channel rows are probability distributions, that one release never
leaks more than its capacity, and that the odometer refuses releases over
budget.

Run a single test with `-k`, for example `uv run pytest -q -k channel`.

## Linting

```bash
uv run ruff check src tests          # report issues
uv run ruff check --fix src tests    # apply safe fixes
uv run ruff format src tests         # format
```

Drop the `uv run` prefix inside an activated pip venv.

## Using the odometer from Python

The modules can be used directly, for example to try a new sharing policy:

```python
import numpy as np

from pdodo.cohort import SCHEDULES, make_cohort
from pdodo.odometer import Odometer, Recipient
from pdodo.release import Policy, channel

patient = make_cohort(1, seed=0)[0]
policy = Policy(block_hours=2, flip=0.25)
_, P = channel(patient.params, policy)  # P[schedule, output]: the release channel

uniform = np.full(len(SCHEDULES), 1 / len(SCHEDULES))
odo = Odometer()
odo.add(Recipient("vendor", prior=uniform, budget_bits=5.0))

for day in range(1, 8):
    if odo.would_exceed("vendor", P):
        print(f"day {day}: blocked, budget would be exceeded")
        break
    total = odo.record("vendor", P)
    print(f"day {day}: {total:.2f} bits, guessing bound {odo.recipients['vendor'].bound():.3f}")
```

```text
day 1: 1.96 bits, guessing bound 0.060
day 2: 3.93 bits, guessing bound 0.234
day 3: blocked, budget would be exceeded
```

`Odometer.record` raises `PermissionError` if a release would exceed the
recipient's budget, and `Odometer.collusion_bits()` bounds what all recipients
learn if they pool their releases.

## What it does

| Step | Module | Starter version |
| --- | --- | --- |
| Synthetic patients | `cohort.py`, `pkpd.py` | 200 patients; levodopa PK fixed, two personal PD parameters (`ke0`, `ec50`); secret = one of 65 dose schedules (first dose 06:00-09:00, interval 3-5 h) |
| Twin | `twin.py` | personal parameters fitted from 7 days of noisy 5-minute symptom readings (least squares; Bayesian in the full project) |
| Release | `release.py` | daily "off" forecast for 08:00-20:00, coarsened to 1-3 h blocks and randomised (each bit flipped with probability p) |
| Odometer | `odometer.py` | per-recipient sum of multiplicative Bayes capacity (min-entropy leakage) in bits; bound on the recipient's guessing chance = min(1, prior chance x 2^bits) |
| Attack | `attack.py` | optimal Bayesian MAP attacker that knows the twin, the policy and its prior |

Two recipients are modelled: a **vendor** who knows nothing (uniform prior over
65 schedules) and a **carer** who knows the prescribed dose interval.

The leakage measure and its composition rule follow Alvim, Chatzikokolakis,
McIver, Morgan, Palamidessi and Smith, *The Science of Quantitative
Information Flow* (Springer, 2020). Each module's docstring states its model
and equations.

## Starter results

`results/summary.csv` and `results/bound_vs_attack.png`: 200 patients x 5
trials, 1-14 days of shared forecasts, four sharing policies.

![Odometer bound against the MAP attack, per policy](results/bound_vs_attack.png)

- **No violations.** The attack never beats the odometer bound beyond
  sampling error, for any policy, recipient or number of days.
- **Tight for one release.** For the vendor after one day the attack matches
  the bound (for example 0.22 against 0.20, and 0.10 against 0.10), as theory
  predicts for a uniform prior.
- **Loose over time.** Summing per-release capacities overestimates leakage
  from repeated noisy copies of the same forecast: the bound reaches 1 within
  a few days while the best attack plateaus at 0.1-0.4. Tightening this
  composition bound is the main research question of the funded project.
- **Cost in usefulness.** Released bits agree with the person's true off
  status 90% of the time at 10% flips and 65% at 35% flips with 3 h blocks,
  while the vendor's one-day guessing chance falls from 0.22 to 0.03.

## Project layout

```text
.
├── src/
│   ├── pdodo/                     # the research code
│   │   ├── pkpd.py                # analytic levodopa PK/PD model
│   │   ├── cohort.py              # synthetic patients, the 65 candidate schedules
│   │   ├── twin.py                # sensor simulation and twin fitting
│   │   ├── release.py             # sharing policies and their channels
│   │   ├── odometer.py            # leakage accounting and budgets
│   │   ├── attack.py              # MAP attacker
│   │   └── reproduce.py           # end-to-end experiment -> results/
│   └── open_science_parkinsons/   # placeholder package behind the `open-science-parkinsons` script
├── tests/test_pdodo.py            # unit tests
├── results/                       # committed outputs of pdodo.reproduce
├── pyproject.toml                 # metadata, dependencies, dev group, build backend
├── uv.lock                        # exact dependency versions (uv)
├── requirements.lock              # the same pins exported for pip and the Makefile
├── .python-version                # Python version uv uses (3.13)
├── Makefile                       # pip-based shortcuts
└── LICENSE                        # Apache-2.0
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: No module named 'pdodo'` | The project isn't installed in the environment you're using: run `uv sync` or `pip install -e .`, then use `uv run ...` or activate the venv. |
| `requires a different Python: ... not in '>=3.13'` | Use Python 3.13+. With uv: `uv python install 3.13`, then `uv sync`. With pip: recreate the venv with a 3.13 interpreter. |
| `pip install --group dev` is not recognised | pip is older than 25.1: run `python -m pip install --upgrade pip`, or `pip install pytest ruff`. |
| `make` fails with `No module named pytest` or an old `.venv` | `make` reuses an existing `.venv` without reinstalling: run `make clean` (this also deletes `results/`) or `uv sync`, then retry. |
| `uv sync --locked` says the lockfile needs updating | `pyproject.toml` was changed without re-locking: run `uv lock` and commit `uv.lock`. |
| Matplotlib tries to open a window or fails on a headless server | Not expected: `reproduce.py` forces the non-interactive `Agg` backend. Make sure you run it as `python -m pdodo.reproduce`. |
| Numbers differ slightly from the committed CSV | See [Exactness across machines](#exactness-across-machines). |

## Roadmap (funded project)

1. Bayesian twin fitting (PyMC/NumPyro) and realism checks against the MJFF
   Levodopa Response Study (used under its data use agreement, never
   redistributed).
2. Tighter composition accounting for repeated releases.
3. A machine-learning attacker that does not know the twin; free-text
   summaries as a release type.
4. Zenodo archive with DOI.

## Licence

Apache-2.0 (see `LICENSE`). Every source file carries an SPDX identifier.
