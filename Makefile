# Linux/macOS entry points. On Windows use scripts/tasks.ps1 with the same task names.
PY := backend/.venv/bin/python

.PHONY: setup migrate up up-memory test test-backend test-frontend e2e lint typecheck format

setup:
	python3 -m venv backend/.venv
	$(PY) -m pip install -e "backend[dev]"
	cd frontend && npm ci && npx playwright install chromium

migrate:
	cd backend && .venv/bin/alembic upgrade head

up: migrate
	(cd backend && .venv/bin/uvicorn app.api.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) ; wait

up-memory:
	(cd backend && PERSISTENCE_BACKEND=memory .venv/bin/uvicorn app.api.main:app --port 8000) & \
	(cd frontend && npm run dev) ; wait

test: test-backend test-frontend e2e

test-backend:
	cd backend && .venv/bin/python -m pytest --cov=app --cov-report=term-missing
	cd backend && .venv/bin/python -m pytest tests/unit/domain --cov=app/domain --cov-fail-under=95 -q

test-frontend:
	cd frontend && npm run test:unit

e2e:
	cd frontend && npm run test:e2e

lint:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run lint

typecheck:
	cd backend && .venv/bin/mypy app
	cd frontend && npm run typecheck

format:
	cd backend && .venv/bin/ruff check --fix . && .venv/bin/ruff format .
	cd frontend && npm run format
