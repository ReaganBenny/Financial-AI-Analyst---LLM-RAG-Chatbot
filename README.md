# Financial RAG Analyst (FinSight AI)

Production-style LLM + RAG chatbot for document-grounded financial research.

## What It Does
- Answers filing/transcript questions with citations.
- Supports temporal retrieval for quarter-over-quarter and year-over-year prompts.
- Converts markdown tables into searchable semantic statements.
- Tracks risk-term frequency over time by company.
- Enforces guardrails: no buy/sell advice, no price prediction.
- Supports PDF document ingestion (annual reports, regulatory filings).
- Optional API key authentication for production deployments.

## Architecture

```text
User Query
  -> [API Key Auth (optional)]
  -> Guardrail + Temporal Intent Parser
  -> Metadata-aware Retriever (local vector index)
  -> Relevant chunks (narrative + table-derived)
  -> LLM synthesis (or fallback summarizer)
  -> Grounded answer + citations + metrics
```

## Project Structure

```text
financial-rag-analyst/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── health.py
│   │   ├── ingest.py
│   │   ├── query.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── config.py
│   │   ├── embeddings.py
│   │   ├── llm.py
│   │   ├── prompts.py
│   │   ├── retriever.py
│   │   └── vector_store.py
│   ├── middleware/
│   │   └── auth.py
│   ├── rag/
│   │   ├── chunker.py
│   │   ├── citation.py
│   │   ├── ingestion.py
│   │   ├── table_parser.py
│   │   └── temporal.py
│   └── evaluation/
│       ├── faithfulness.py
│       ├── latency.py
│       └── relevance.py
├── data/
│   ├── raw/sample_financial_docs.json
│   ├── processed/
│   └── embeddings/
├── frontend/ui/app.py
├── scripts/
│   ├── ingest_reports.py
│   ├── ingest_transcripts.py
│   ├── ingest_pdfs.py
│   └── run_eval.py
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_auth.py
│   ├── test_chunker.py
│   ├── test_citation.py
│   ├── test_embeddings.py
│   ├── test_evaluation.py
│   ├── test_guardrails.py
│   ├── test_ingestion.py
│   ├── test_llm.py
│   ├── test_retriever.py
│   ├── test_table_parser.py
│   ├── test_temporal.py
│   └── test_vector_store.py
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── Makefile
├── requirements.txt
└── .env.example
```

## Quickstart

1. Create environment and install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Configure env:
```bash
cp .env.example .env
# add OPENAI_API_KEY for full LLM + embedding mode
```

3. Ingest sample docs:
```bash
make ingest
```

4. Run backend:
```bash
make api
```

5. Run frontend (new terminal):
```bash
make ui
```

UI: http://localhost:8501
API docs: http://localhost:8000/docs

## PDF Ingestion

Ingest PDF financial documents (annual reports, regulatory filings):

```bash
# Single PDF
python scripts/ingest_pdfs.py path/to/report.pdf --company "Reliance" --year 2024 --quarter Q3

# All PDFs in a directory
python scripts/ingest_pdfs.py path/to/pdf_folder/ --company "TCS" --year 2024

# Using Makefile
make ingest-pdf PDF=path/to/file.pdf COMPANY=Reliance YEAR=2024 QUARTER=Q3
```

## Docker Deployment

Run the full stack (API + UI + Qdrant) with Docker Compose:

```bash
# Build and start all services
make docker-up

# Stop all services
make docker-down
```

Services:
- **API**: http://localhost:8000
- **UI**: http://localhost:8501
- **Qdrant**: http://localhost:6333

## API Authentication

Optional API key authentication can be enabled by setting `API_AUTH_KEY` in your `.env` file:

```bash
API_AUTH_KEY=your-secret-key-here
```

When enabled, all API requests (except `/health` and `/docs`) must include the header:
```
X-API-Key: your-secret-key-here
```

When `API_AUTH_KEY` is not set, authentication is disabled (development mode).

## API Endpoints
- `GET /health`
- `POST /api/ingest`
- `POST /api/query`
- `GET /api/query/risk-trends?company=TCS`

### Query Example

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How did Reliance perform in Q3 FY24 compared to Q3 FY23?",
    "filters": {"company": "Reliance"}
  }'
```

## Testing

Run the full test suite:

```bash
# Quick run
make test

# Verbose with tracebacks
make test-verbose
```

Test coverage includes:
- **Unit tests**: chunker, table parser, citation, embeddings, vector store, temporal parsing
- **Integration tests**: retriever, LLM client (guardrails + fallback), ingestion pipeline
- **API tests**: all endpoints via FastAPI TestClient
- **Auth tests**: API key middleware scenarios

## Evaluation
Run default offline eval set:

```bash
make eval
```

Scores reported:
- `faithfulness`
- `relevance`
- `citations`
- `refused`

## Safety and Compliance Guardrails
- Blocks queries asking for buy/sell recommendations.
- Blocks price prediction intent.
- Restricts answers to retrieved context.
- Returns explicit limitations when context is insufficient.

## Sample Data

The project includes 12 sample documents covering:
- **Reliance**: Q2 FY24, Q3 FY23, Q3 FY24 earnings calls + FY24 annual report
- **TCS**: Q1-Q3 FY24 earnings calls + FY23/FY24 annual reports
- **Infosys**: Q2-Q3 FY24 earnings calls + FY24 annual report

All data is for demo/development purposes only.

## Production Upgrade Path
- Replace local JSON vector index with Qdrant/Pinecone (Docker Compose already includes Qdrant).
- Add OCR and robust table extraction for PDF ingestion.
- Enable API key authentication via `API_AUTH_KEY`.
- Add audit logs and rate limits.
- Add citation-level claim checking and benchmark suite.
