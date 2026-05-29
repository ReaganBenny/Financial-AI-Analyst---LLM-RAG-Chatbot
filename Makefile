.PHONY: ingest ingest-pdf api ui eval test docker-up docker-down

ingest:
	python scripts/ingest_reports.py

ingest-pdf:
	@echo "Usage: make ingest-pdf PDF=path/to/file.pdf COMPANY=Name YEAR=2024 QUARTER=Q1"
	python scripts/ingest_pdfs.py $(PDF) --company "$(COMPANY)" --year $(YEAR) --quarter $(QUARTER)

api:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

ui:
	streamlit run frontend/ui/app.py

eval:
	python scripts/run_eval.py

test:
	pytest -q

test-verbose:
	pytest -v --tb=short

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
