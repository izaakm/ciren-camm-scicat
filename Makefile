SHELL := /bin/bash

CONDA_ENV ?= $(shell grep '^name:' environment.yml | sed -e 's/^name: //')
CONDA_RUN := conda run -n $(CONDA_ENV)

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

clean:
	@if [ -f .env ] ; then rm -iv .env ; fi
