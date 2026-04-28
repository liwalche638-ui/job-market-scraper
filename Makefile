.PHONY: build run scrape test test-integration logs clean help

# ── Docker ─────────────────────────────────────────────────
build:                        ## Build the Docker image
	docker compose build

run:                          ## Run the scraper with default params
	docker compose up scraper

scrape:                       ## Run with custom params — make scrape KEYWORD="mlops" LOCATION="Lyon" PAGES=3
	docker compose run --rm scraper python -m app.main \
		--keyword "$(or $(KEYWORD), data engineer)" \
		--location "$(or $(LOCATION), Paris)" \
		--max-pages "$(or $(PAGES), 5)"

logs:                         ## Follow scraper logs
	docker compose logs -f scraper

clean:                        ## Stop and remove containers + volumes
	docker compose down -v

# ── Tests ───────────────────────────────────────────────────
test:                         ## Run unit tests in Docker
	docker compose --profile test up tests

test-integration:             ## Run integration tests in Docker (real HTTP calls)
	docker compose --profile integration up tests-integration

# ── Local (venv) ────────────────────────────────────────────
test-local:                   ## Run unit tests locally
	pytest tests/test_basics.py -v

test-integration-local:       ## Run integration tests locally
	pytest tests/test_integration.py -v -m integration

# ── Help ────────────────────────────────────────────────────
help:                         ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-25s\033[0m %s\n", $$1, $$2}'