.PHONY: setup dev dev-backend dev-frontend test build run clean

setup:
	uv sync --project backend
	npm --prefix frontend install

dev:
	$(MAKE) -j2 dev-backend dev-frontend

dev-backend:
	cd backend && uv run uvicorn main:app --reload --port 8000

dev-frontend:
	npm --prefix frontend run dev

test:
	cd backend && uv run pytest -q

build:
	npm --prefix frontend run build

run: build
	cd backend && uv run uvicorn main:app --port 8000

clean:
	rm -rf frontend/dist backend/.venv
