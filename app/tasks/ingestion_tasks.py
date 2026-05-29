from __future__ import annotations

from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def extract_pdf_text(file_path: str) -> str:
    """Extract plain text from a PDF using PyMuPDF (fast, no image extraction)."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        pages = []
        for page in doc:
            text = page.get_text("text")  # plain-text mode, fastest
            if text.strip():
                pages.append(text)
        doc.close()
        return "\n\n".join(pages)
    except ImportError:
        pass

    # Fallback: pdfplumber (slower but always available)
    try:
        import pdfplumber
        pages = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(text)
        return "\n\n".join(pages)
    except Exception as exc:
        logger.exception("PDF text extraction failed for %s: %s", file_path, exc)
        return ""


# Keep the old name as an alias so ingest.py import doesn't break
def extract_pdf_data(file_path: str, _document_id: str, _images_dir: Path):
    """Extract text only — image extraction removed (not used in UI)."""
    text = extract_pdf_text(file_path)
    return text, []  # empty images list
