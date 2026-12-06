# SPDX-License-Identifier: Apache-2.0
PY ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: reproduce test clean

$(BIN)/python:
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r requirements.lock
	$(BIN)/pip install -q --no-deps -e .

reproduce: $(BIN)/python  ## rebuild results/ from synthetic patients (~1 min)
	$(BIN)/python -m pdodo.reproduce

test: $(BIN)/python
	$(BIN)/python -m pytest -q

clean:
	rm -rf $(VENV) results
