.PHONY: install backend frontend dev build run test clean

install:
	cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -q --upgrade pip && pip install -q -r requirements.txt
	cd frontend && npm install
	@echo "Copy backend/.env.example to backend/.env and configure keys (optional)."

backend:
	cd backend && . .venv/bin/activate && uvicorn app.main:app --host 127.0.0.1 --port 8091 --reload

frontend:
	cd frontend && npm run dev

dev:
	@echo "Run in two terminals:"
	@echo "  make backend     # API on http://127.0.0.1:8091"
	@echo "  make frontend    # UI on http://127.0.0.1:5173"

build:
	cd frontend && npm run build

run: build
	cd backend && . .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8091

test:
	cd backend && . .venv/bin/activate && python -m pytest tests -q

clean:
	rm -rf backend/.venv backend/data backend/static frontend/node_modules frontend/dist
