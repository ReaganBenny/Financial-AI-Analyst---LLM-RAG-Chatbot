"""PDF ingestion script — extracts text from PDF files and ingests into the vector store.

Usage:
    python scripts/ingest_pdfs.py path/to/file.pdf [--company COMPANY] [--year YEAR] [--quarter Q1]

If a directory is passed instead of a single file, all .pdf files in that directory are ingested.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings
from app.core.embeddings import EmbeddingClient
from app.core.vector_store import LocalVectorStore
from app.rag.chunker import create_chunks


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract text from a PDF using pdfplumber (primary) with camelot for tables."""
    try:
        import pdfplumber
    except ImportError:
        print("ERROR: pdfplumber is required. Install with: pip install pdfplumber")
        sys.exit(1)

    pages_text: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            # Also try to extract tables and convert to markdown
            tables = page.extract_tables()
            for table in tables:
                if table:
                    md_table = _table_to_markdown(table)
                    text += "\n\n" + md_table
            pages_text.append(text)

    return "\n\n".join(pages_text)


def _table_to_markdown(table: list[list[str | None]]) -> str:
    """Convert a pdfplumber extracted table to markdown format."""
    if not table or not table[0]:
        return ""

    rows: list[str] = []
    for i, row in enumerate(table):
        cells = [str(cell or "").strip() for cell in row]
        rows.append("| " + " | ".join(cells) + " |")
        if i == 0:
            rows.append("| " + " | ".join("---" for _ in cells) + " |")

    return "\n".join(rows)


def ingest_single_pdf(
    pdf_path: Path,
    vector_store: LocalVectorStore,
    settings,
    company: str = "Unknown",
    year: int = 0,
    quarter: str = "NA",
    document_type: str = "regulatory_filing",
) -> dict:
    """Extract text from a single PDF and ingest into the vector store."""
    print(f"  Extracting text from {pdf_path.name}...")
    text = extract_text_from_pdf(pdf_path)

    if not text.strip():
        print(f"  WARNING: No text extracted from {pdf_path.name}")
        return {"file": str(pdf_path), "documents": 0, "chunks": 0}

    document_id = pdf_path.stem
    source_id = pdf_path.stem.replace(" ", "_")

    metadata = {
        "company": company,
        "year": year,
        "quarter": quarter,
        "document_type": document_type,
        "section": "general",
        "source_file": pdf_path.name,
    }

    chunks = create_chunks(
        document_id=document_id,
        text=text,
        base_metadata=metadata,
        source_id=source_id,
        max_chunk_chars=settings.max_chunk_chars,
        overlap_chars=settings.chunk_overlap_chars,
    )

    inserted = vector_store.upsert_text_chunks(chunks)
    print(f"  Ingested {inserted} chunks from {pdf_path.name}")
    return {"file": str(pdf_path), "documents": 1, "chunks": inserted}


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PDF financial documents into the RAG index")
    parser.add_argument("path", help="Path to a PDF file or directory of PDFs")
    parser.add_argument("--company", default="Unknown", help="Company name")
    parser.add_argument("--year", type=int, default=0, help="Fiscal year")
    parser.add_argument("--quarter", default="NA", choices=["NA", "Q1", "Q2", "Q3", "Q4"], help="Quarter")
    parser.add_argument("--doc-type", default="regulatory_filing",
                        choices=["earnings_call", "annual_report", "regulatory_filing"],
                        help="Document type")
    args = parser.parse_args()

    settings = get_settings()
    embedder = EmbeddingClient(settings)
    store = LocalVectorStore(settings.index_path, embedder)

    target = Path(args.path)

    if target.is_file() and target.suffix.lower() == ".pdf":
        result = ingest_single_pdf(
            target, store, settings,
            company=args.company, year=args.year,
            quarter=args.quarter, document_type=args.doc_type,
        )
        print(result)
    elif target.is_dir():
        pdfs = sorted(target.glob("*.pdf"))
        if not pdfs:
            print(f"No PDF files found in {target}")
            return
        print(f"Found {len(pdfs)} PDF files in {target}")
        total_chunks = 0
        for pdf in pdfs:
            result = ingest_single_pdf(
                pdf, store, settings,
                company=args.company, year=args.year,
                quarter=args.quarter, document_type=args.doc_type,
            )
            total_chunks += result["chunks"]
        print(f"\nTotal: ingested {total_chunks} chunks from {len(pdfs)} PDFs")
    else:
        print(f"ERROR: {target} is not a valid PDF file or directory.")
        sys.exit(1)


if __name__ == "__main__":
    main()
