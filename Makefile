.PHONY: setup dev test lint fmt

setup:
	cd backend && python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
	cd frontend && npm ci

dev:
	(cd backend && .venv/bin/python manage.py migrate && .venv/bin/python manage.py runserver) & \
	(cd frontend && npm run dev)

test:
	cd backend && .venv/bin/pytest --cov
	cd frontend && npm test

lint:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run typecheck

fmt:
	cd backend && .venv/bin/ruff format . && .venv/bin/ruff check --fix .
