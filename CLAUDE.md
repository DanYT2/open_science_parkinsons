# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`pdodo` is a person-held privacy odometer for a Parkinson's digital twin, part of a thesis project. It tracks per recipient how much shared "off"-period forecasts leak about the secret levodopa dose schedule, measured as multiplicative Bayes capacity (min-entropy leakage). The method follows Alvim et al., *The Science of Quantitative Information Flow* (2020). All data is synthetic. Do not add real patient data: the MJFF dataset on the roadmap is under a data use agreement and must never be committed.

## Commands

uv is the primary workflow (Python 3.13+, pinned in `.python-version`):

```bash
uv sync                              # create .venv with runtime + dev deps from uv.lock
uv run python -m pdodo.reproduce     # full experiment -> results/ (~25 s); exit code 1 if any bound violation
uv run pytest -q                     # all tests (tests/test_pdodo.py)
uv run pytest -q -k channel          # single test by name substring
uv run ruff check src tests          # lint (default ruff rules, no custom config)
uv run ruff format src tests
```

The pip/Makefile path (`make reproduce`, `make test`, `make clean`) installs from `requirements.lock`. `make clean` also deletes `results/`, and `make` reuses an existing `.venv` without reinstalling.

After any dependency change, re-export the pip lock and commit `pyproject.toml`, `uv.lock` and `requirements.lock` together:

```bash
uv export --format requirements-txt --no-hashes --no-emit-project -o requirements.lock
```

## Architecture

The pipeline in `src/pdodo/`, wired together by `reproduce.py`:

1. **`pkpd.py`**: analytic levodopa PK/PD model. Population PK constants are fixed; each patient has two personal PD parameters (`PDParams`: `ke0`, `ec50`). `hourly_off_flags` gives 12 hourly off/on bits for 08:00-20:00. The `_distinct` helper guards the analytic solution when `ke0` is close to the PK rate constants.
2. **`cohort.py`**: the secret. `SCHEDULES` lists 65 candidate schedules (13 first-dose times × 5 intervals, 4 doses). The schedule index is the secret everything else revolves around.
3. **`twin.py`**: simulates noisy 5-minute sensor readings, then fits `PDParams` by least squares in log-parameter space. The schedule is assumed known to the twin.
4. **`release.py`**: a `Policy` (block size, flip probability) turns the twin's forecast into released bits: coarsen to blocks (a block is off if any hour in it is), then flip each bit at random. `channel()` builds the full channel matrix `P[schedule, output]` by enumerating all `2^m` outputs (m = 12 / block_hours). That is 4096 columns for 1 h blocks, so watch memory and time if you change the window or block sizes.
5. **`odometer.py`**: `capacity_bits(P)` = log2 Σ_y max_s P[s, y]. `Odometer` sums capacities per `Recipient` (additive in bits = multiplicative composition). Its bound is `min(1, V(prior) · 2^bits)`. `record` raises `PermissionError` when a release would go over budget.
6. **`attack.py`**: the optimal MAP attacker. `output_index` maps bit-vectors to channel columns MSB-first, which must stay consistent with the `itertools.product` ordering in `release.channel`.

**`reproduce.py`** is the deciding experiment: 200 patients × 5 trials × 4 policies × 2 recipients (`vendor` = uniform prior, `carer` = knows the dose interval) × 1-14 days. A violation is when the 95% Wilson lower bound on attack success exceeds the averaged odometer bound. It writes `results/summary.csv` and `results/bound_vs_attack.png`, which are committed outputs. Rerun it and commit the updated results whenever a change affects them.

Reproducibility notes:
- One `default_rng(SEED=2027)` stream is consumed in a fixed order (twin fitting, then releases per policy/recipient/patient/trial). Reordering loops or adding RNG draws changes every downstream number.
- `matplotlib.use("Agg")` must come before the pyplot import (hence the `# noqa: E402` lines).
- Expect ±0.001 differences in `attack_success` across platforms from argmax ties.

`src/open_science_parkinsons/` is only a placeholder entry-point package. Both packages ship via `[tool.uv.build-backend] module-name`.

## Conventions

- Every source file starts with `# SPDX-License-Identifier: Apache-2.0` (Apache-2.0 licence).
- Each module's docstring states its model and equations. Keep these in sync when changing the maths.
- Commit messages use Conventional Commits with a module scope, e.g. `feat(odometer): ...`.
- The README documents the results, CSV columns and starter findings in detail. Update it when outputs or behaviour change.
