SHELL := bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help
.PHONY: help setup up down seed migration dev preview lint lint-github typecheck test openapi check e2e \
	release deploy smoke rollback undeploy

API := apps/api
WEB := apps/web
EDGE := infra/edge
PYTHON ?= python3
COMMITS ?= main..HEAD
PRE_COMMIT := uvx pre-commit@4.7.0
LOCAL_ENV := $(if $(wildcard $(API)/.env),,APP_ENV=local)
GENERATED := $(API)/openapi.json $(WEB)/src/platform/api/schema.d.ts
export TEST_DATABASE_URL ?= postgresql+psycopg://efd:efd@127.0.0.1:5432/efd_test

in_api = $(if $(wildcard $(API)),cd $(API) && $(1),@echo "skip: $(API) not found")
in_web = $(if $(wildcard $(WEB)),cd $(WEB) && $(1),@echo "skip: $(WEB) not found")
in_edge = $(if $(wildcard $(EDGE)),cd $(EDGE) && $(1),@echo "skip: $(EDGE) not found")

help: ## List targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-z0-9]+:.*## / {printf "  %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Install git hooks, API, web and edge dependencies, the Playwright browser
	$(PRE_COMMIT) install --hook-type pre-commit --hook-type commit-msg --hook-type pre-push
	$(call in_api,uv sync --frozen)
	$(call in_web,pnpm install --frozen-lockfile)
	$(call in_web,pnpm exec playwright install chromium)
	$(call in_edge,pnpm install --frozen-lockfile)

up: ## Start Postgres and Mailpit (or use running ones), migrate, seed
	scripts/dev/up.sh
	scripts/dev/migrate.sh
	scripts/dev/seed.sh

down: ## Stop the compose services
	scripts/dev/down.sh

seed: ## Validate the content pack and load it (idempotent)
	scripts/dev/seed.sh

migration: ## New Alembic revision: make migration m="add x"
	scripts/dev/migration.sh "$(m)"

dev: ## API (8000) and web (3000) dev servers; Ctrl-C stops both
	scripts/dev/dev.sh

preview: ## Build the web export and serve it from the API on 127.0.0.1:8000
	scripts/dev/preview.sh

lint: lint-github ## Repo lint scripts, workflow lint, shellcheck, ruff, import-linter, eslint, stylelint
	$(PYTHON) scripts/lint/no_comments.py
	$(PYTHON) scripts/lint/product_name.py
	$(PYTHON) scripts/lint/commit_msg.py --range $(COMMITS)
	uvx --from shellcheck-py@0.12.0.1 shellcheck scripts/*/*.sh
	$(call in_api,uv run ruff check .)
	$(call in_api,uv run ruff format --check .)
	$(call in_api,uv run lint-imports)
	$(call in_web,pnpm lint)
	$(call in_edge,pnpm lint)

lint-github: ## actionlint, zizmor and the Dependabot schema on .github/
	uvx --from actionlint-py@1.7.12.25 actionlint
	uvx zizmor@1.33.1 --offline .github
	uvx check-jsonschema@0.40.0 --builtin-schema vendor.dependabot .github/dependabot.yml

typecheck: ## mypy and tsc
	$(call in_api,uv run mypy)
	$(call in_web,pnpm typecheck)
	$(call in_edge,pnpm typecheck)

test: ## Lint script tests, pytest, vitest
	$(PYTHON) -m unittest discover -q -s scripts/lint/tests -t scripts/lint
	$(call in_api,uv run pytest)
	$(call in_web,pnpm test)
	$(call in_edge,pnpm test)

openapi: ## Regenerate apps/api/openapi.json and the web schema types
	$(call in_api,$(LOCAL_ENV) uv run python -m app.cli export-openapi)
	$(call in_web,pnpm gen:api)

check: lint typecheck test ## What a PR must pass: lint, types, tests, web build, OpenAPI drift
	$(call in_web,pnpm build)
	$(MAKE) --no-print-directory openapi
	git diff --exit-code -- $(GENERATED)

e2e: up ## Playwright against the preview (390 and 1280 px)
	scripts/dev/e2e.sh

release: ## Build the API image and web export of HEAD into .deploy/ (clean tree; PLATFORM=linux/arm64)
	scripts/deploy/release.sh local

deploy: ## Migrate, seed and start a release on the local target: make deploy [SHA=abc1234]
	scripts/deploy/deploy.sh local $(SHA)

smoke: ## Health, pages, security headers and proxy trust through https://localhost:8443
	scripts/deploy/smoke.sh local

rollback: ## Redeploy the SHA before the current one on the local target
	scripts/deploy/rollback.sh local

undeploy: ## Stop the local target; CLEAN=1 also drops volumes, secrets and certificates
	scripts/deploy/undeploy.sh local
