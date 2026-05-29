from __future__ import annotations

import io
import json
import logging
import tempfile
import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Request, UploadFile

from app.api.schemas import IngestRequest, IngestResponse
from app.rag.chunker import create_chunks
from app.rag.ingestion import ingest_all_raw_json, ingest_json_documents

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".json", ".md", ".csv"}

# Minimum image dimensions — skip tiny decorative elements / icons
MIN_IMAGE_WIDTH = 50
MIN_IMAGE_HEIGHT = 50


@router.post("", response_model=IngestResponse)
def ingest(payload: IngestRequest, request: Request) -> IngestResponse:
    settings = request.app.state.settings
    vector_store = request.app.state.vector_store

    if payload.json_file:
        file_path = Path(payload.json_file)
        if not file_path.is_absolute():
            file_path = settings.raw_data_dir / payload.json_file
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

        stats = ingest_json_documents(file_path, vector_store, settings)
        return IngestResponse(status="ok", details={"file": str(file_path), **stats})

    summary = ingest_all_raw_json(vector_store, settings)
UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

from fastapi import BackgroundTasks
from app.tasks.ingestion_tasks import extract_pdf_data

INGEST_JOBS = {}

def process_pdf_job(job_id: str, file_path: Path, company: str, year: str, quarter: str, document_type: str, filename: str, vector_store, settings):
    try:
        INGEST_JOBS[job_id]["progress"] = 10
        
        try:
            year_int = int(year.strip()) if year.strip().isdigit() else 0
        except (ValueError, AttributeError):
            year_int = 0

        suffix = Path(filename).suffix.lower()
        document_id = Path(filename).stem.replace(" ", "_").strip()
        if not document_id:
            document_id = job_id
        source_id = document_id

        extracted_images = []
        if suffix == ".pdf":
            text, extracted_images = extract_pdf_data(str(file_path), document_id, settings.images_dir)
        else:
            with open(file_path, "rb") as f:
                content_bytes = f.read()
            text = content_bytes.decode("utf-8", errors="replace")

        if not text.strip():
            INGEST_JOBS[job_id]["status"] = "failed"
            INGEST_JOBS[job_id]["error"] = "No text extracted from file"
            return
            
        INGEST_JOBS[job_id]["progress"] = 40

        page_images = {}
        for img_info in extracted_images:
            pg = img_info.get("page", -1)
            page_images.setdefault(pg, []).append(img_info["url_path"])

        metadata: dict[str, Any] = {
            "company": company,
            "year": year_int,
            "quarter": quarter,
            "document_type": document_type,
            "section": "general",
            "source_file": filename,
        }
        if extracted_images:
            metadata["has_images"] = True
            metadata["image_count"] = len(extracted_images)

        chunks = create_chunks(
            document_id=document_id,
            text=text,
            base_metadata=metadata,
            source_id=source_id,
            max_chunk_chars=2200,
            overlap_chars=100,
        )

        INGEST_JOBS[job_id]["progress"] = 60

        total_pages = max((img["page"] for img in extracted_images), default=0)
        if total_pages > 0 and chunks:
            pages_per_chunk = max(1, total_pages // len(chunks))
            for i, chunk in enumerate(chunks):
                start_page = i * pages_per_chunk + 1
                end_page = (i + 1) * pages_per_chunk + 1
                chunk_images = []
                for pg in range(start_page, end_page + 1):
                    chunk_images.extend(page_images.get(pg, []))
                if chunk_images:
                    chunk["metadata"]["images"] = chunk_images
                    
        # ── Embed in batches and report incremental progress (80 → 98%) ──
        from app.core.embeddings import _BATCH_SIZE, QuotaExhaustedError
        texts = [c["text"] for c in chunks]
        total_batches = max(1, (len(texts) + _BATCH_SIZE - 1) // _BATCH_SIZE)

        embeddings: list = []
        _quota_exhausted = False
        for b_idx in range(0, len(texts), _BATCH_SIZE):
            batch_texts = texts[b_idx : b_idx + _BATCH_SIZE]
            if _quota_exhausted:
                batch_embs = [vector_store.embedding_client._hash_embedding(t) for t in batch_texts]
            else:
                try:
                    batch_embs = vector_store.embedding_client.embed_texts(batch_texts)
                except QuotaExhaustedError:
                    logger.warning("Embedding quota exhausted during ingest — switching to BM25-only for remaining batches")
                    _quota_exhausted = True
                    batch_embs = [vector_store.embedding_client._hash_embedding(t) for t in batch_texts]
            embeddings.extend(batch_embs)
            done = (b_idx // _BATCH_SIZE) + 1
            pct = 80 + int(18 * done / total_batches)
            INGEST_JOBS[job_id]["progress"] = pct
            INGEST_JOBS[job_id]["status_detail"] = f"Embedding batch {done}/{total_batches}"

        # Inject pre-computed embeddings so upsert skips re-embedding
        for chunk, emb in zip(chunks, embeddings):
            chunk["_embedding"] = emb

        inserted = vector_store.upsert_text_chunks(chunks)

        INGEST_JOBS[job_id]["progress"] = 100
        INGEST_JOBS[job_id]["status"] = "completed"
        INGEST_JOBS[job_id]["chunks"] = inserted
        INGEST_JOBS[job_id]["images_extracted"] = len(extracted_images)

    except Exception as e:
        logger.exception("Background job %s failed", job_id)
        INGEST_JOBS[job_id]["status"] = "failed"
        INGEST_JOBS[job_id]["error"] = str(e)
    finally:
        try:
            file_path.unlink()
        except OSError:
            pass

@router.post("/upload", response_model=IngestResponse)
async def upload_and_ingest(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    company: str = Form("Unknown"),
    year: str = Form("0"),
    quarter: str = Form("NA"),
    document_type: str = Form("document"),
) -> IngestResponse:
    """Upload a document file and ingest it into the vector index in the background.

    Supported file types: PDF, TXT, JSON, MD, CSV.
    """
    settings = request.app.state.settings
    vector_store = request.app.state.vector_store

    filename = file.filename or "uploaded_file"
    suffix = Path(filename).suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    job_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{job_id}_{filename}"

    # Write the file down locally or to shared volume
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        year_int = int(year.strip()) if year.strip().isdigit() else 0
    except (ValueError, AttributeError):
        year_int = 0

    INGEST_JOBS[job_id] = {"status": "processing", "progress": 0}

    background_tasks.add_task(
        process_pdf_job,
        job_id,
        file_path,
        company,
        year,
        quarter,
        document_type,
        filename,
        vector_store,
        settings,
    )

    return IngestResponse(
        status="ok",
        details={
            "job_id": job_id,
            "status": "processing",
        },
    )


@router.get("/status/{job_id}")
def get_status(job_id: str):
    job = INGEST_JOBS.get(job_id)
    if not job:
        return {"status": "not_found"}
    return job


# ── PDF Helpers ─────────────────────────────────────────────────

def _extract_pdf_text(content_bytes: bytes, filename: str) -> str:
    """Extract text from PDF bytes using pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="pdfplumber is required for PDF processing. Install with: pip install pdfplumber",
        )

    pages_text: list[str] = []
    with pdfplumber.open(io.BytesIO(content_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            # Extract tables and convert to markdown
            for table in page.extract_tables():
                if table:
                    page_text += "\n\n" + _table_to_markdown(table)
            pages_text.append(page_text)

    return "\n\n".join(pages_text)


def _extract_pdf_images(
    content_bytes: bytes,
    document_id: str,
    images_dir: Path,
) -> list[dict[str, Any]]:
    """Extract images from PDF pages and save them to disk.

    Returns a list of dicts with keys: page, filename, url_path, width, height.
    """
    # Try PyMuPDF (fitz) first — best image extraction. Fall back to pdfplumber.
    try:
        return _extract_images_with_fitz(content_bytes, document_id, images_dir)
    except ImportError:
        pass

    try:
        return _extract_images_with_pdfplumber(content_bytes, document_id, images_dir)
    except Exception:
        logger.exception("Image extraction failed for document %s", document_id)
        return []


def _extract_images_with_fitz(
    content_bytes: bytes,
    document_id: str,
    images_dir: Path,
) -> list[dict[str, Any]]:
    """Extract images using PyMuPDF (fitz) — highest quality extraction."""
    import fitz  # PyMuPDF

    doc_images_dir = images_dir / document_id
    doc_images_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    doc = fitz.open(stream=content_bytes, filetype="pdf")

    for page_num in range(len(doc)):
        page = doc[page_num]
        image_list = page.get_images(full=True)

        for img_idx, img in enumerate(image_list):
            xref = img[0]
            try:
                base_image = doc.extract_image(xref)
                if not base_image:
                    continue

                image_bytes = base_image["image"]
                ext = base_image.get("ext", "png")
                width = base_image.get("width", 0)
                height = base_image.get("height", 0)

                # Skip tiny / decorative images
                if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
                    continue

                img_filename = f"page{page_num + 1}_img{img_idx + 1}.{ext}"
                img_path = doc_images_dir / img_filename
                img_path.write_bytes(image_bytes)

                results.append({
                    "page": page_num + 1,
                    "filename": img_filename,
                    "url_path": f"/static/images/{document_id}/{img_filename}",
                    "width": width,
                    "height": height,
                })
            except Exception:
                continue

    doc.close()
    logger.info("Extracted %d images from %s using PyMuPDF", len(results), document_id)
    return results


def _extract_images_with_pdfplumber(
    content_bytes: bytes,
    document_id: str,
    images_dir: Path,
) -> list[dict[str, Any]]:
    """Fallback: extract images using pdfplumber (renders page regions as images)."""
    import pdfplumber
    from PIL import Image

    doc_images_dir = images_dir / document_id
    doc_images_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    with pdfplumber.open(io.BytesIO(content_bytes)) as pdf:
        for page_num, page in enumerate(pdf.pages):
            page_images = page.images
            if not page_images:
                continue

            for img_idx, img_meta in enumerate(page_images):
                try:
                    # Crop the image region from the rendered page
                    x0 = float(img_meta.get("x0", 0))
                    top = float(img_meta.get("top", 0))
                    x1 = float(img_meta.get("x1", x0 + 100))
                    bottom = float(img_meta.get("bottom", top + 100))

                    width = x1 - x0
                    height = bottom - top
                    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
                        continue

                    # Render the cropped region
                    cropped = page.crop((x0, top, x1, bottom))
                    pil_image = cropped.to_image(resolution=150).original

                    img_filename = f"page{page_num + 1}_img{img_idx + 1}.png"
                    img_path = doc_images_dir / img_filename
                    pil_image.save(str(img_path), format="PNG")

                    results.append({
                        "page": page_num + 1,
                        "filename": img_filename,
                        "url_path": f"/static/images/{document_id}/{img_filename}",
                        "width": int(width),
                        "height": int(height),
                    })
                except Exception:
                    continue

    logger.info("Extracted %d images from %s using pdfplumber", len(results), document_id)
    return results


def _table_to_markdown(table: list[list[str | None]]) -> str:
    """Convert a pdfplumber table to markdown format."""
    if not table or not table[0]:
        return ""
    rows: list[str] = []
    for i, row in enumerate(table):
        cells = [str(cell or "").strip() for cell in row]
        rows.append("| " + " | ".join(cells) + " |")
        if i == 0:
            rows.append("| " + " | ".join("---" for _ in cells) + " |")
    return "\n".join(rows)

