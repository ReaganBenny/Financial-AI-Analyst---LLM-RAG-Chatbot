"""Query, documents, and risk-trend endpoints."""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from fastapi import APIRouter, Request

from app.api.schemas import (
    CitationOut,
    QueryRequest,
    QueryResponse,
    RetrievedChunkOut,
    WebSourceOut,
)
from app.agents.orchestrator import AgentOrchestrator
from app.evaluation.faithfulness import faithfulness_score
from app.evaluation.latency import Timer
from app.evaluation.relevance import context_relevance_score
from app.rag.citation import compact_citations

router = APIRouter(prefix="/api/query", tags=["query"])

# ── In-memory query cache ──────────────────────────────────────────────────────
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_CACHE_TTL_SECONDS = 300  # 5 minutes
_CACHE_MAX_SIZE = 200


def _cache_key(payload: QueryRequest) -> str:
    data = {
        "query": payload.query.strip().lower(),
        "filters": payload.filters.model_dump() if payload.filters else None,
        "answer_mode": payload.answer_mode,
        "web_search_enabled": payload.web_search_enabled,
    }
    return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _cache_get(key: str) -> dict[str, Any] | None:
    entry = _CACHE.get(key)
    if entry and (time.time() - entry[0]) < _CACHE_TTL_SECONDS:
        return entry[1]
    if entry:
        del _CACHE[key]
    return None


def _cache_set(key: str, value: dict[str, Any]) -> None:
    if len(_CACHE) >= _CACHE_MAX_SIZE:
        oldest = min(_CACHE, key=lambda k: _CACHE[k][0])
        del _CACHE[oldest]
    _CACHE[key] = (time.time(), value)


def _is_follow_up(query: str) -> bool:
    return query.strip().startswith("[Conversation context:")


def _retrieval_query(query: str) -> str:
    """Extract the bare follow-up question for vector search.

    When the query has a conversation-context prefix, the full string (including
    prior Q&A) degrades retrieval quality. We pass only the follow-up sentence
    to the embedder so semantic search stays focused.
    """
    match = __import__("re").search(r"Follow-up question:\s*(.+)$", query, __import__("re").DOTALL)
    if match:
        return match.group(1).strip()
    return query


# ── Query endpoint ─────────────────────────────────────────────────────────────

@router.post("", response_model=QueryResponse)
def query(payload: QueryRequest, request: Request) -> QueryResponse:
    settings = request.app.state.settings
    retriever = request.app.state.retriever
    llm = request.app.state.llm

    # Cache lookup — skip cache for follow-up queries with conversation history
    if not _is_follow_up(payload.query):
        cache_k = _cache_key(payload)
        cached = _cache_get(cache_k)
        if cached:
            return QueryResponse(**cached)
    else:
        cache_k = None

    metadata_filter: dict = {}
    if payload.filters:
        if payload.filters.company:
            metadata_filter["company"] = payload.filters.company
        if payload.filters.year is not None:
            metadata_filter["year"] = payload.filters.year
        if payload.filters.quarter:
            metadata_filter["quarter"] = payload.filters.quarter
        if payload.filters.document_type:
            metadata_filter["document_type"] = payload.filters.document_type

    web_search_enabled = payload.web_search_enabled and settings.web_search_enabled

    # Use only the bare question for vector search; full query (with context) goes to LLM
    retrieval_q = _retrieval_query(payload.query)

    if web_search_enabled:
        orchestrator = AgentOrchestrator()
        result = orchestrator.run(
            query=payload.query,
            retrieval_query=retrieval_q,
            retriever=retriever,
            llm=llm,
            settings=settings,
            metadata_filter=metadata_filter or None,
            web_search_enabled=True,
            top_k=payload.top_k,
            answer_mode=payload.answer_mode,
        )

        response = QueryResponse(
            answer=result["answer"],
            key_points=result["key_points"],
            citations=[CitationOut(**c) for c in result["citations"]],
            retrieved=[
                RetrievedChunkOut(
                    source_id=r["source_id"],
                    score=r["score"],
                    text_preview=r["text"][:300],
                    metadata=r.get("metadata", {}),
                )
                for r in result["retrieved"]
            ],
            limitations=result["limitations"],
            refused=result["refused"],
            llm_used=result.get("llm_used", True),
            latency_ms=result["latency_ms"],
            faithfulness=result["faithfulness"],
            relevance=result["relevance"],
            web_sources=[WebSourceOut(**ws) for ws in result.get("web_sources", [])],
        )
    else:
        with Timer("classic_query") as timer:
            retrieved = retriever.retrieve(
                query=retrieval_q,
                top_k=payload.top_k or settings.top_k,
                metadata_filter=metadata_filter or None,
            )
            citations = compact_citations(retrieved)
            result = llm.answer(payload.query, retrieved, citations, answer_mode=payload.answer_mode)

        response = QueryResponse(
            answer=result["answer"],
            key_points=result.get("key_points", []),
            citations=[CitationOut(**c) for c in citations],
            retrieved=[
                RetrievedChunkOut(
                    source_id=r["source_id"],
                    score=r["score"],
                    text_preview=r["text"][:300],
                    metadata=r.get("metadata", {}),
                )
                for r in retrieved
            ],
            limitations=result.get("limitations", []),
            refused=bool(result.get("refused", False)),
            llm_used=result.get("llm_used", True),
            latency_ms=timer.result.duration_ms,
            faithfulness=faithfulness_score(result["answer"], retrieved),
            relevance=context_relevance_score(retrieval_q, retrieved),
            web_sources=[],
        )

    # Store in cache if eligible
    if cache_k and not response.refused:
        _cache_set(cache_k, response.model_dump())

    return response


# ── List companies ─────────────────────────────────────────────────────────────

NIFTY_50_SENSEX = sorted([
    # Nifty 50
    "Adani Enterprises", "Adani Ports", "Apollo Hospitals", "Asian Paints",
    "Axis Bank", "Bajaj Auto", "Bajaj Finance", "Bajaj Finserv",
    "Bharti Airtel", "BPCL", "Britannia", "Cipla", "Coal India",
    "Divi's Laboratories", "Dr Reddy's", "Eicher Motors", "Grasim",
    "HCL Tech", "HDFC Bank", "HDFC Life", "Hero MotoCorp", "Hindalco",
    "HUL", "ICICI Bank", "IndusInd Bank", "Infosys", "ITC",
    "JSW Steel", "Kotak Bank", "L&T", "LTIMindtree", "M&M",
    "Maruti", "Nestle India", "NTPC", "ONGC", "Power Grid",
    "Reliance", "SBI", "SBI Life", "Shriram Finance", "Sun Pharma",
    "Tata Consumer", "Tata Motors", "Tata Steel", "TCS", "Tech Mahindra",
    "Titan", "UltraTech", "Wipro",
    # Nifty Next 50 (completes Nifty 100)
    "ABB India", "Adani Green Energy", "Adani Total Gas", "Ambuja Cements",
    "Astral", "Avenue Supermarts", "Berger Paints", "Bosch",
    "Cholaman Inv", "Colgate-Palmolive", "Crompton Greaves",
    "Cummins India", "DLF", "Godrej Consumer", "Godrej Properties",
    "Havells India", "HDFC AMC", "ICICI Lombard", "ICICI Pru Life",
    "Indian Hotels", "Info Edge", "IOC", "Jubilant FoodWorks",
    "Lodha", "Lupin", "Marico", "Muthoot Finance", "Naukri",
    "Pidilite", "PI Industries", "Persistent Systems", "Petronet LNG",
    "Procter & Gamble", "SBI Cards", "Siemens", "Tata Power",
    "Torrent Pharma", "TVS Motor", "United Spirits", "Vedanta",
    "Voltas", "Zomato", "Zydus Lifesciences",
    # Additional large-cap Nifty 100 constituents
    "ACC", "Bank of Baroda", "Canara Bank", "Container Corp",
    "GAIL", "Gujarat Titan Gas", "IDFC First Bank", "Indian Railway Finance",
    "Mankind Pharma", "Max Healthcare", "Motherson Sumi", "MRF",
    "Page Industries", "PNB", "Polycab", "Trent",
])


@router.get("/companies")
def list_companies(request: Request) -> dict:
    vs = request.app.state.vector_store
    indexed = set(vs.list_companies())
    merged = sorted(set(NIFTY_50_SENSEX) | indexed)
    return {"companies": merged}


# ── List indexed documents ─────────────────────────────────────────────────────

@router.get("/documents")  # mounted under /api/query but also registered at /api/documents below
def _documents_via_query(request: Request) -> dict:
    return _build_documents_response(request)


def _build_documents_response(request: Request) -> dict:
    vs = request.app.state.vector_store
    docs: dict[str, dict[str, Any]] = {}

    for record in vs.all_records():
        sid = record.source_id
        if sid not in docs:
            docs[sid] = {
                "source_id": sid,
                "company": record.metadata.get("company", ""),
                "year": record.metadata.get("year", ""),
                "quarter": record.metadata.get("quarter", ""),
                "document_type": record.metadata.get("document_type", ""),
                "chunk_count": 0,
            }
        docs[sid]["chunk_count"] += 1

    return {
        "documents": list(docs.values()),
        "total_chunks": vs.record_count(),
    }


# ── Risk trends ────────────────────────────────────────────────────────────────

_RISK_TERMS = ["regulatory", "compliance", "litigation", "forex", "supply chain",
               "data privacy", "cybersecurity", "attrition", "geopolitical"]


@router.get("/risk-trends")
def risk_trends(company: str, request: Request) -> dict:
    vs = request.app.state.vector_store
    periods: dict[tuple[str, int], dict[str, int]] = {}

    for record in vs.all_records():
        meta = record.metadata
        if meta.get("company", "").lower() != company.lower():
            continue
        quarter = meta.get("quarter", "")
        year = meta.get("year", 0)
        if not quarter or not year:
            continue
        key = (quarter, int(year))
        text_lower = record.text.lower()
        counts = periods.setdefault(key, {})
        for term in _RISK_TERMS:
            cnt = text_lower.count(term)
            if cnt:
                counts[term] = counts.get(term, 0) + cnt

    timeline = []
    for (q, y), counts in sorted(periods.items(), key=lambda x: (x[0][1], x[0][0])):
        timeline.append({
            "quarter": q, "year": y, "counts": counts,
            "total": sum(counts.values()),
        })

    return {"company": company, "timeline": timeline}
