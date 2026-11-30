SHELL := /bin/bash

CONDA_ENV ?= $(shell grep '^name:' environment.yml | sed -e 's/^name: //')
CONDA_RUN := conda run -n $(CONDA_ENV)

PYTHON ?= python3
VENV := .venv

.PHONY: dev
dev:
	@cat src/templates/env.dev | envsubst > .env
	@echo "Copied: src/templates/env.dev -> .env"
	
.PHONY: prod
prod:
	@cat src/templates/env.prod | envsubst > .env
	@echo "Copied: src/templates/env.prod -> .env"
	
.PHONY: environment.yml
environment.yml:
	conda env export --name $(CONDA_ENV) --from-history | grep -v '^prefix' > environment.yml

.PHONY: venv
venv:
	rm -rf $(VENV)
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -e '.[dev]'

clean:
	@if [ -f .env ] ; then rm -iv .env ; fi
