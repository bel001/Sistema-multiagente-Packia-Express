.PHONY: up down reset logs test build smoke ai tools

up:
	docker compose up --build -d

down:
	docker compose down

reset:
	docker compose down -v --remove-orphans
	docker compose up --build -d

logs:
	docker compose logs -f --tail=200

build:
	docker compose build --pull

test:
	cd backend && python -m pytest -q
	cd frontend && npm run typecheck && npm run build

smoke:
	python scripts/smoke_test.py

ai:
	docker compose --profile ai up --build -d

tools:
	docker compose --profile tools up -d
