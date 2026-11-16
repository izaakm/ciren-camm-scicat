SHELL := /bin/bash

CONDA_ENV ?= $(shell grep '^name:' environment.yml | sed -e 's/^name: //')
CONDA_RUN := conda run -n $(CONDA_ENV)

.PHONY: dev
dev: rm_env
	@cp -nv src/templates/env.dev .env
	
.PHONY: prod
prod: rm_env
	@cp -nv src/templates/env.prod .env
	
.PHONY: rm_env
rm_env:
	@if [ -f .env ] ; then \
		echo ".env file exists" ; \
		echo "---" ; \
		cat .env ; \
		echo "---" ; \
		rm -i .env ; \
	fi

.PHONY: environment.yml
environment.yml:
	conda env export --name $(CONDA_ENV) --from-history | grep -v '^prefix' > environment.yml
