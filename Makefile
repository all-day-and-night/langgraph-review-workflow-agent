.PHONY: db-up db-down db-reset migrate api ui ingest test phoenix

db-up:
	docker compose up -d

phoenix:
	docker compose up -d phoenix

db-down:
	docker compose down

db-reset:
	docker compose down -v && docker compose up -d

migrate:
	poetry run alembic upgrade head

api:
	poetry run uvicorn app.main:app --reload

ui:
	PYTHONPATH=. poetry run streamlit run app/ui/chat.py

ingest:
	poetry run python scripts/ingest_policies.py

seed:
	poetry run python scripts/seed_data.py

test:
	poetry run pytest
