.PHONY: install run test lint fmt typecheck audit lock docker up down
install:
	uv sync && uv run pre-commit install
run:
	FLASK_DEBUG=1 SEED_DEMO_DATA=true SESSION_COOKIE_SECURE=false uv run flask --app uhp_app run
test:
	uv run pytest
lint:
	uv run ruff check . && uv run ruff format --check .
fmt:
	uv run ruff check --fix . && uv run ruff format .
typecheck:
	uv run mypy uhp_app
audit:
	uv run pip-audit
lock:
	uv lock --upgrade
docker:
	docker build -t uhp-app .
up:
	docker compose up --build
down:
	docker compose down
