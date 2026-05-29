"""
Generate an elaborate, well-detailed PowerPoint presentation for the
Financial RAG Analyst (FinSight AI) project.
"""
from __future__ import annotations

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# ── Paths ──────────────────────────────────────
ARTIFACT_DIR = os.path.expanduser(
    "~/.gemini/antigravity/brain/865d5405-20e7-4441-9c7f-e869ec2b6842"
)

SWAGGER_IMG = None
STREAMLIT_IMG = None
ARCH_IMG = None
TECH_IMG = None

# Find the images dynamically
for f in os.listdir(ARTIFACT_DIR):
    fp = os.path.join(ARTIFACT_DIR, f)
    if f.startswith("swagger_docs") and f.endswith(".png"):
        SWAGGER_IMG = fp
    elif f.startswith("streamlit_ui") and f.endswith(".png"):
        STREAMLIT_IMG = fp
    elif f.startswith("architecture_diagram") and f.endswith(".png"):
        ARCH_IMG = fp
    elif f.startswith("tech_stack_diagram") and f.endswith(".png"):
        TECH_IMG = fp

# ── Colour palette ─────────────────────────────
NAVY = RGBColor(0x0B, 0x14, 0x2F)
DARK_BG = RGBColor(0x10, 0x18, 0x30)
TEAL = RGBColor(0x00, 0xBB, 0xCC)
LIGHT_BLUE = RGBColor(0x5D, 0x9C, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GREY = RGBColor(0xCC, 0xCC, 0xCC)
ACCENT_GREEN = RGBColor(0x2E, 0xCC, 0x71)
ACCENT_ORANGE = RGBColor(0xF3, 0x9C, 0x12)
SOFT_WHITE = RGBColor(0xE8, 0xE8, 0xE8)

SLIDE_WIDTH = Inches(13.33)
SLIDE_HEIGHT = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_WIDTH
prs.slide_height = SLIDE_HEIGHT


# ── Helper functions ───────────────────────────
def set_bg(slide, color=NAVY):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_title(slide, text, top=Inches(0.4), left=Inches(0.6), width=Inches(12), font_size=36, color=WHITE, bold=True):
    txBox = slide.shapes.add_textbox(left, top, width, Inches(0.7))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    return txBox


def add_subtitle(slide, text, top=Inches(1.15), left=Inches(0.6), width=Inches(12), font_size=18, color=LIGHT_GREY):
    txBox = slide.shapes.add_textbox(left, top, width, Inches(0.5))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    return txBox


def add_body(slide, lines, top=Inches(2.0), left=Inches(0.8), width=Inches(11.5), font_size=16, color=SOFT_WHITE, line_spacing=1.4):
    txBox = slide.shapes.add_textbox(left, top, width, Inches(4.5))
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = line
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.space_after = Pt(8)
    return txBox


def add_accent_bar(slide, top=Inches(1.05), color=TEAL):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), top, Inches(3), Pt(4))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def add_image_slide(slide, img_path, title_text, subtitle_text=""):
    set_bg(slide, NAVY)
    add_title(slide, title_text)
    if subtitle_text:
        add_subtitle(slide, subtitle_text)
    add_accent_bar(slide)
    if img_path and os.path.exists(img_path):
        slide.shapes.add_picture(img_path, Inches(1.0), Inches(1.9), width=Inches(11.3))


# ════════════════════════════════════════════════
# SLIDE 1 — Title Slide
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
set_bg(slide, DARK_BG)

add_title(slide, "FinSight AI", top=Inches(2.2), left=Inches(0.8), font_size=54, color=TEAL)
add_subtitle(slide, "Financial RAG Analyst", top=Inches(3.1), left=Inches(0.8), font_size=32, color=WHITE)
add_body(slide, [
    "Production-style LLM + RAG chatbot for document-grounded financial research",
    "",
    "Built with FastAPI • OpenAI GPT-4.1-mini • Streamlit • Docker",
], top=Inches(4.0), left=Inches(0.8), font_size=18, color=LIGHT_GREY)

# accent line
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.0), Inches(4), Pt(3))
shape.fill.solid()
shape.fill.fore_color.rgb = TEAL
shape.line.fill.background()


# ════════════════════════════════════════════════
# SLIDE 2 — Problem Statement
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Problem Statement")
add_accent_bar(slide)
add_body(slide, [
    "•  Financial analysts spend hours manually searching through filings, earnings call transcripts,",
    "   and annual reports to extract key metrics and compare performance across quarters.",
    "",
    "•  Existing search tools return raw documents without synthesis or grounding,",
    "   leaving analysts to piece together answers from scattered sources.",
    "",
    "•  There is a need for a system that can:",
    "     ‣  Answer complex financial queries with cited sources",
    "     ‣  Support temporal comparisons (YoY, QoQ) across filing periods",
    "     ‣  Convert tabular data into searchable semantic statements",
    "     ‣  Enforce compliance guardrails (no buy/sell advice, no predictions)",
    "     ‣  Track risk-term trends over time by company",
], font_size=17)


# ════════════════════════════════════════════════
# SLIDE 3 — Key Features
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Key Features")
add_accent_bar(slide)
add_body(slide, [
    "🔍  Source-Grounded Q&A — Answers filing/transcript questions with inline citations",
    "",
    "📊  Temporal Retrieval — Supports QoQ and YoY comparisons by parsing quarter/year intent",
    "",
    "📋  Table Parsing — Converts markdown tables into searchable semantic statements",
    "",
    "⚠️  Risk Tracking — Monitors risk-term frequency over time (regulatory, FX, supply chain, etc.)",
    "",
    "🛡️  Safety Guardrails — Blocks buy/sell advice, price predictions, and investment recommendations",
    "",
    "📄  Multi-Format Ingestion — Supports PDF, JSON, TXT, CSV, and Markdown document upload",
    "",
    "🔐  API Key Authentication — Optional middleware for production deployments",
    "",
    "📈  Quality Metrics — Real-time faithfulness, relevance scoring, and latency tracking",
], font_size=16)


# ════════════════════════════════════════════════
# SLIDE 4 — Architecture Diagram
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_image_slide(slide, ARCH_IMG, "System Architecture", "End-to-end RAG pipeline with guardrails, temporal retrieval, and fallback summarization")


# ════════════════════════════════════════════════
# SLIDE 5 — Technology Stack
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_image_slide(slide, TECH_IMG, "Technology Stack", "Python ecosystem powering the entire application")


# ════════════════════════════════════════════════
# SLIDE 6 — Project Structure
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Project Structure")
add_accent_bar(slide)

# Left column
add_body(slide, [
    "📁 app/",
    "   ├── main.py              — FastAPI app factory",
    "   ├── api/                  — REST endpoints",
    "   │   ├── health.py        — Health check",
    "   │   ├── ingest.py        — Document ingestion",
    "   │   ├── query.py         — Query + risk trends",
    "   │   └── schemas.py       — Pydantic models",
    "   ├── core/                 — Core services",
    "   │   ├── config.py        — Settings & env vars",
    "   │   ├── embeddings.py    — Embedding client",
    "   │   ├── llm.py           — LLM client + guardrails",
    "   │   ├── prompts.py       — System prompts",
    "   │   ├── retriever.py     — RAG retriever",
    "   │   └── vector_store.py  — Local vector index",
], top=Inches(1.9), left=Inches(0.6), width=Inches(6), font_size=13, color=SOFT_WHITE)

# Right column
add_body(slide, [
    "   ├── rag/                  — RAG pipeline",
    "   │   ├── chunker.py       — Sliding window chunking",
    "   │   ├── citation.py      — Citation generation",
    "   │   ├── ingestion.py     — Document ingestion logic",
    "   │   ├── table_parser.py  — Table → statements",
    "   │   └── temporal.py      — Temporal intent parsing",
    "   ├── evaluation/           — Quality metrics",
    "   │   ├── faithfulness.py  — Faithfulness scoring",
    "   │   ├── relevance.py     — Relevance scoring",
    "   │   └── latency.py       — Latency timer",
    "   └── middleware/auth.py    — API key auth",
    "",
    "📁 frontend/ui/app.py        — Streamlit UI",
    "📁 tests/                    — 14 test modules",
], top=Inches(1.9), left=Inches(6.8), width=Inches(6), font_size=13, color=SOFT_WHITE)


# ════════════════════════════════════════════════
# SLIDE 7 — RAG Pipeline Deep Dive
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "RAG Pipeline — Deep Dive")
add_accent_bar(slide)
add_body(slide, [
    "1. DOCUMENT INGESTION",
    "   • JSON documents are loaded from data/raw/  with metadata (company, year, quarter, type)",
    "   • PDF ingestion via pdfplumber with OCR support",
    "   • Each document is split into sections by heading detection (regex-based)",
    "",
    "2. CHUNKING (Sliding Window)",
    "   • Max chunk size: 1,400 characters with 180-character overlap",
    "   • Markdown tables are extracted and converted to semantic statements:",
    '     e.g.  | Metric | Q3 FY24 |  →  "[section] Revenue → Q3 FY24: ₹2.35L Cr"',
    "   • Each chunk gets a deterministic SHA-1 based ID for deduplication",
    "",
    "3. EMBEDDING",
    "   • Production: OpenAI text-embedding-3-large model",
    "   • Fallback: Deterministic hash-based 256-dim embeddings (no API key needed)",
    "",
    "4. VECTOR STORAGE",
    "   • Local JSONL-based vector index (data/embeddings/index.jsonl)",
    "   • Cosine similarity search with metadata filtering",
    "   • Supports upsert for incremental indexing",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 8 — Temporal Retrieval
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Temporal Retrieval Engine")
add_accent_bar(slide)
add_body(slide, [
    "The temporal parser enables quarter-aware and year-aware financial queries.",
    "",
    "HOW IT WORKS:",
    '   • Parses quarter patterns: "Q1", "Q2", "Q3", "Q4" from user queries',
    '   • Parses fiscal year patterns: "FY24", "FY 2024" from user queries',
    '   • Detects YoY intent: "year over year", "vs last year", "yoy"',
    "",
    "EXAMPLE QUERIES:",
    '   → "How did Reliance perform in Q3 FY24 compared to Q3 FY23?"',
    "      Parsed:  Q3/2024  +  Q3/2023  (comparison mode)",
    "",
    '   → "What were TCS margins in Q1 FY24 YoY?"',
    "      Parsed:  Q1/2024  +  Q1/2023  (auto-generated previous year)",
    "",
    "RETRIEVAL STRATEGY:",
    "   • Splits top_k budget equally across detected periods",
    "   • Applies metadata filters (quarter + year) per period",
    "   • Deduplicates results and re-ranks by cosine similarity score",
    "   • Falls back to unscoped search if temporal filter yields no results",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 9 — LLM & Guardrails
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "LLM Integration & Safety Guardrails")
add_accent_bar(slide)
add_body(slide, [
    "LLM CLIENT (app/core/llm.py):",
    "   • Model: OpenAI GPT-4.1-mini with JSON response format",
    "   • System prompt enforces source-grounding: FinSight persona",
    "   • Returns structured JSON: answer, key_points, citation_ids, limitations",
    "   • Graceful fallback: local extractive summarizer when API key is missing",
    "",
    "SAFETY GUARDRAILS (app/core/prompts.py):",
    "   • Pre-query regex filter blocks prohibited patterns:",
    '     ‣  "buy", "sell", "target price", "should I invest"',
    '     ‣  "prediction", "multibagger", "next week price", "tomorrow price"',
    "   • System prompt rules:",
    "     ‣  Use ONLY provided context — no hallucination",
    "     ‣  Never give investment advice or price predictions",
    "     ‣  Cite sources for every key claim",
    "     ‣  Distinguish facts from inference",
    "     ‣  Mention conflicts if numbers don't agree",
    "",
    "FALLBACK SUMMARIZER:",
    "   • Extracts top 4 chunks, truncates to 220 chars each",
    "   • Returns grounded bullet-point summary with citation IDs",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 10 — Evaluation Framework
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Evaluation Framework")
add_accent_bar(slide)
add_body(slide, [
    "Every query response includes real-time quality metrics:",
    "",
    "📊  FAITHFULNESS SCORE  (app/evaluation/faithfulness.py)",
    "   • Splits the answer into sentence-level claims",
    "   • Tokenizes each claim and checks word overlap with retrieved context",
    "   • A claim is 'supported' if ≥ 45% of its tokens appear in context",
    "   • Score = supported_claims / total_claims  (0.0 to 1.0)",
    "",
    "📊  RELEVANCE SCORE  (app/evaluation/relevance.py)",
    "   • Tokenizes the user query into significant terms (length > 2)",
    "   • For each retrieved chunk, calculates query-term overlap ratio",
    "   • Score = average overlap across all retrieved chunks  (0.0 to 1.0)",
    "",
    "⏱️  LATENCY TRACKING  (app/evaluation/latency.py)",
    "   • Context-manager based timer using time.perf_counter()",
    "   • Measures end-to-end retrieval + LLM synthesis time in milliseconds",
    "",
    "📋  OFFLINE EVALUATION (scripts/run_eval.py)",
    "   • Batch evaluation over predefined question set",
    "   • Reports: faithfulness, relevance, citations, refused counts",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 11 — API Endpoints
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "REST API Endpoints")
add_accent_bar(slide)
add_body(slide, [
    "ENDPOINT                          METHOD     DESCRIPTION",
    "─────────────────────────────────────────────────────────────────────",
    "/health                           GET        Health check — returns status and env",
    "/api/ingest                       POST       Ingest all raw JSON from data/raw/",
    "/api/ingest/upload                POST       Upload & index a single document (PDF/TXT/JSON)",
    "/api/query                        POST       Run RAG query with optional filters",
    "/api/query/companies              GET        List available companies (Nifty 50 + indexed)",
    "/api/query/risk-trends?company=X  GET        Risk-term frequency timeline for a company",
    "",
    "QUERY REQUEST SCHEMA:",
    '   { "query": "...",  "top_k": 6,  "filters": {"company": "...", "year": 2024, "quarter": "Q3"} }',
    "",
    "QUERY RESPONSE SCHEMA:",
    "   answer, key_points[], citations[], retrieved[], limitations[],",
    "   refused (bool), latency_ms, faithfulness, relevance",
    "",
    "AUTHENTICATION:",
    "   • Optional API key via X-API-Key header (activated by API_AUTH_KEY env var)",
    "   • Public paths exempt: /health, /docs, /openapi.json, /redoc",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 12 — API Docs Screenshot
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_image_slide(slide, SWAGGER_IMG, "API Documentation — Swagger UI", "Auto-generated interactive API docs at http://localhost:8000/docs")


# ════════════════════════════════════════════════
# SLIDE 13 — Frontend Screenshot
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_image_slide(slide, STREAMLIT_IMG, "Frontend — Streamlit Interface", "FinSight AI Financial Research Copilot at http://localhost:8501")


# ════════════════════════════════════════════════
# SLIDE 14 — Frontend Features
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Frontend Features — Streamlit UI")
add_accent_bar(slide)
add_body(slide, [
    "SIDEBAR FILTERS:",
    "   • Company dropdown — populated from Nifty 50/Sensex master list + indexed data",
    "   • Year, Quarter, Document Type filters for scoped queries",
    "",
    "DOCUMENT UPLOAD SECTION:",
    "   • Drag-and-drop file upload (PDF, TXT, JSON, MD, CSV)",
    "   • Company, Year, Quarter, Document Type metadata fields",
    "   • One-click 'Upload & Index Document' button",
    "   • Real-time feedback on indexing success and chunk count",
    "",
    "QUERY SECTION:",
    "   • Multi-line text area for natural language questions",
    "   • 'Run Query' — executes RAG pipeline and displays:",
    "     ‣  Synthesized answer with key points",
    "     ‣  Quality metrics (latency, faithfulness, relevance, refused)",
    "     ‣  Citations with source labels",
    "     ‣  Retrieved context chunks with similarity scores",
    "   • 'Load Risk Trend' — displays interactive line chart of risk mentions over time",
    "     ‣  Powered by Altair/Streamlit with Pandas DataFrames",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 15 — Testing
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Testing Strategy")
add_accent_bar(slide)
add_body(slide, [
    "COMPREHENSIVE TEST SUITE — 14 test modules covering all components:",
    "",
    "UNIT TESTS:",
    "   • test_chunker.py         — Sliding window chunking, section splitting",
    "   • test_table_parser.py    — Markdown table → semantic statements",
    "   • test_citation.py        — Citation label generation",
    "   • test_embeddings.py      — Hash-based fallback embeddings",
    "   • test_vector_store.py    — JSONL indexing, cosine similarity, metadata filtering",
    "   • test_temporal.py        — Temporal intent parsing, YoY detection",
    "   • test_guardrails.py      — Prohibited pattern detection",
    "",
    "INTEGRATION TESTS:",
    "   • test_retriever.py       — Full retrieval pipeline with temporal scoping",
    "   • test_llm.py             — LLM client with guardrails + fallback mode",
    "   • test_ingestion.py       — End-to-end JSON ingestion pipeline",
    "   • test_evaluation.py      — Faithfulness + relevance scoring",
    "",
    "API & AUTH TESTS:",
    "   • test_api.py             — All endpoints via FastAPI TestClient",
    "   • test_auth.py            — API key middleware scenarios",
    "",
    "RUN:  make test  |  make test-verbose  |  pytest -v",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 16 — Docker & Deployment
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Docker & Deployment")
add_accent_bar(slide)
add_body(slide, [
    "DOCKER COMPOSE — Full-stack deployment with 3 services:",
    "",
    "   SERVICE          PORT      DESCRIPTION",
    "   ─────────────────────────────────────────────────────",
    "   api              8000      FastAPI backend (Uvicorn)",
    "   ui               8501      Streamlit frontend",
    "   qdrant           6333      Qdrant vector database",
    "",
    "DOCKERFILE (Multi-stage):",
    "   • Base: python:3.11-slim",
    "   • Installs requirements.txt",
    "   • Runs uvicorn with --host 0.0.0.0",
    "",
    "MAKEFILE COMMANDS:",
    "   make api            — Start backend locally",
    "   make ui             — Start frontend locally",
    "   make ingest         — Ingest sample documents",
    "   make ingest-pdf     — Ingest PDF documents",
    "   make test           — Run test suite",
    "   make eval           — Run offline evaluation",
    "   make docker-up      — Build & start all Docker services",
    "   make docker-down    — Stop all Docker services",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 17 — Sample Data
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Sample Data Coverage")
add_accent_bar(slide)
add_body(slide, [
    "The project includes 12 sample financial documents for demonstration:",
    "",
    "COMPANY        DOCUMENTS                              PERIODS",
    "───────────────────────────────────────────────────────────────────",
    "Reliance       Earnings Call Transcripts               Q2 FY24, Q3 FY23, Q3 FY24",
    "               Annual Report                          FY24",
    "",
    "TCS            Earnings Call Transcripts               Q1 FY24, Q2 FY24, Q3 FY24",
    "               Annual Reports                         FY23, FY24",
    "",
    "Infosys        Earnings Call Transcripts               Q2 FY24, Q3 FY24",
    "               Annual Report                          FY24",
    "",
    "DATA FORMAT:",
    "   • JSON array with fields: id, text, company, year, quarter, document_type, source_id",
    "   • Metadata supports multi-dimensional filtering",
    "",
    "⚠️  All data is synthetic / for demo and development purposes only.",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 18 — Production Upgrade Path
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_title(slide, "Future Scope & Production Upgrade Path")
add_accent_bar(slide)
add_body(slide, [
    "VECTOR DATABASE UPGRADE:",
    "   • Replace local JSONL index with Qdrant / Pinecone for production scale",
    "   • Docker Compose already includes Qdrant service (port 6333)",
    "",
    "ENHANCED DOCUMENT PROCESSING:",
    "   • Add OCR and robust table extraction for scanned PDFs",
    "   • Support for SEC EDGAR filings, BSE/NSE annual reports",
    "",
    "SECURITY & COMPLIANCE:",
    "   • Enable API key authentication via API_AUTH_KEY",
    "   • Add audit logs, rate limiting, and request tracing",
    "   • Role-based access control (RBAC)",
    "",
    "ADVANCED EVALUATION:",
    "   • Citation-level claim checking against source text",
    "   • Automated benchmark suite with golden Q&A pairs",
    "   • A/B testing framework for prompt engineering",
    "",
    "OBSERVABILITY:",
    "   • LLM token usage tracking and cost monitoring",
    "   • Distributed tracing with OpenTelemetry",
    "   • Prometheus metrics + Grafana dashboards",
], font_size=14)


# ════════════════════════════════════════════════
# SLIDE 19 — Thank You
# ════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, DARK_BG)

add_title(slide, "Thank You", top=Inches(2.5), left=Inches(0.8), font_size=54, color=TEAL)
add_subtitle(slide, "FinSight AI — Financial RAG Analyst", top=Inches(3.5), left=Inches(0.8), font_size=28, color=WHITE)
add_body(slide, [
    "Questions & Discussion",
], top=Inches(4.5), left=Inches(0.8), font_size=20, color=LIGHT_GREY)

shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.4), Inches(4), Pt(3))
shape.fill.solid()
shape.fill.fore_color.rgb = TEAL
shape.line.fill.background()


# ── Save ──────────────────────────────────────
output_path = "/Users/reaganbenny/Documents/New project/financial-rag-analyst/FinSight_AI_Presentation.pptx"
prs.save(output_path)
print(f"✅ Presentation saved to: {output_path}")
print(f"   Total slides: {len(prs.slides)}")
