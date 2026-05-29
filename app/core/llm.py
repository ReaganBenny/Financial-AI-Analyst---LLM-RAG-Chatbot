from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.core.config import Settings
from app.core.prompts import PROHIBITED_PATTERNS, REFUSAL_MESSAGE, get_system_prompt

logger = logging.getLogger(__name__)

# Minimum cosine similarity a chunk must have to be included in LLM context
_MIN_CHUNK_SCORE = 0.25
_MAX_CONTEXT_CHUNKS = 5

try:
    from google import genai
except ImportError:
    genai = None  # type: ignore[assignment]


def _parse_llm_json(text: str) -> dict[str, Any]:
    """Strip markdown fences then parse JSON. Raises json.JSONDecodeError on failure."""
    text = text.strip()
    # Strip ```json ... ``` or ``` ... ``` fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._google_client = None

        if settings.google_api_key and genai is not None:
            try:
                self._google_client = genai.Client(api_key=settings.google_api_key)
                logger.info("Google Gemini client initialised (model=%s)", settings.llm_model)
            except Exception as e:
                logger.warning("Failed to create Google Gemini client: %s", e)

    @property
    def _has_llm(self) -> bool:
        return self._google_client is not None

    def is_prohibited_query(self, query: str) -> bool:
        lowered = query.lower()
        return any(re.search(pattern, lowered) for pattern in PROHIBITED_PATTERNS)

    def _filter_chunks(self, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Drop low-relevance chunks to prevent the LLM from hallucinating connections."""
        filtered = [c for c in chunks if c.get("score", 1.0) >= _MIN_CHUNK_SCORE]
        return filtered[:_MAX_CONTEXT_CHUNKS]

    # ── Core LLM call ──────────────────────────────────────────────────────────
    def _call_llm(self, system_prompt: str, user_prompt: str, answer_mode: str = "medium") -> str:
        mode_token_limits = {"easy": 1024, "medium": self._settings.max_answer_tokens, "advanced": 4096}
        max_tokens = mode_token_limits.get(answer_mode, self._settings.max_answer_tokens)

        if self._google_client is None:
            raise RuntimeError("No LLM provider available — set GOOGLE_API_KEY")

        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        cfg = {"temperature": 0.15, "top_p": 0.95, "max_output_tokens": max_tokens}

        # Model fallback chain: primary → fallback on 503 overload / 429 quota
        _primary = self._settings.llm_model
        _fallbacks = ["models/gemini-2.5-flash", "models/gemini-2.5-flash-lite"]
        models_to_try = [_primary] + [m for m in _fallbacks if m != _primary]

        last_exc: Exception | None = None
        for model in models_to_try:
            try:
                response = self._google_client.models.generate_content(
                    model=model, contents=full_prompt, config=cfg,
                )
                if model != _primary:
                    logger.info("LLM fallback succeeded with %s", model)
                return response.text or "{}"
            except Exception as exc:
                s = str(exc)
                if "503" in s or "UNAVAILABLE" in s or "high demand" in s.lower():
                    logger.warning("Model %s overloaded — trying next fallback", model)
                    last_exc = exc
                    continue
                raise  # non-503 errors (quota exhausted, auth) → propagate immediately

        raise last_exc or RuntimeError("All LLM models unavailable")

    def _call_llm_with_retry(self, system_prompt: str, user_prompt: str, answer_mode: str) -> dict[str, Any]:
        """Call LLM and parse JSON. Retries once with explicit JSON reminder if parsing fails."""
        raw = self._call_llm(system_prompt, user_prompt, answer_mode)
        try:
            return _parse_llm_json(raw)
        except json.JSONDecodeError:
            logger.warning("First LLM response was not valid JSON — retrying with explicit JSON reminder")
            retry_prompt = user_prompt + "\n\nIMPORTANT: Your previous response was not valid JSON. Return ONLY the raw JSON object, starting with { and ending with }. No markdown, no explanation."
            raw2 = self._call_llm(system_prompt, retry_prompt, answer_mode)
            return _parse_llm_json(raw2)

    # ── answer() ───────────────────────────────────────────────────────────────
    def answer(
        self,
        query: str,
        retrieved_chunks: list[dict[str, Any]],
        citations: list[dict[str, str]],
        answer_mode: str = "medium",
    ) -> dict[str, Any]:
        if self._settings.strict_guardrails and self.is_prohibited_query(query):
            return {
                "answer": REFUSAL_MESSAGE,
                "key_points": [],
                "citation_ids": [],
                "limitations": ["Query blocked by financial-safety guardrail."],
                "refused": True,
                "llm_used": False,
            }

        if not retrieved_chunks:
            return {
                "answer": "No relevant documents were found in the knowledge base for this query. Try uploading relevant financial reports first.",
                "key_points": [],
                "citation_ids": [],
                "limitations": ["No relevant context retrieved."],
                "refused": False,
                "llm_used": False,
            }

        if not self._has_llm:
            result = self._fallback_answer(query, retrieved_chunks, citations, answer_mode=answer_mode)
            result["llm_used"] = False
            return result

        # Gate low-relevance chunks before sending to LLM
        quality_chunks = self._filter_chunks(retrieved_chunks)
        if len(quality_chunks) < 2:
            return {
                "answer": (
                    "The documents indexed do not contain sufficient relevant information to answer "
                    "this question confidently. Try refining your query or uploading more specific documents."
                ),
                "key_points": [],
                "citation_ids": [],
                "limitations": [f"Only {len(quality_chunks)} chunk(s) met the relevance threshold; insufficient for synthesis."],
                "refused": False,
                "llm_used": False,
            }

        context_blob = "\n\n".join(
            f"[source_id={c['source_id']}] {c['text']}" for c in quality_chunks
        )
        user_prompt = (
            f"Question: {query}\n\n"
            f"Context (use ONLY this — do not use outside knowledge):\n{context_blob}"
        )

        try:
            payload = self._call_llm_with_retry(
                system_prompt=get_system_prompt(mode=answer_mode, web_augmented=False),
                user_prompt=user_prompt,
                answer_mode=answer_mode,
            )
            return {
                "answer": payload.get("answer", ""),
                "key_points": payload.get("key_points", []),
                "citation_ids": payload.get("citation_ids", []),
                "limitations": payload.get("limitations", []),
                "refused": False,
                "llm_used": True,
            }
        except Exception as e:
            logger.exception("LLM call failed after retry: %s", e)
            result = self._fallback_answer(query, retrieved_chunks, citations, answer_mode=answer_mode)
            result["llm_used"] = False
            result["limitations"].append(f"AI synthesis unavailable ({type(e).__name__}); showing raw excerpts.")
            return result

    # ── answer_with_web_context() ──────────────────────────────────────────────
    def answer_with_web_context(
        self,
        query: str,
        retrieved_chunks: list[dict[str, Any]],
        citations: list[dict[str, str]],
        web_results: list,
        answer_mode: str = "medium",
    ) -> dict[str, Any]:
        if self._settings.strict_guardrails and self.is_prohibited_query(query):
            return {
                "answer": REFUSAL_MESSAGE,
                "key_points": [],
                "citation_ids": [],
                "limitations": ["Query blocked by financial-safety guardrail."],
                "refused": True,
                "llm_used": False,
            }

        quality_chunks = self._filter_chunks(retrieved_chunks)

        doc_context = "\n\n".join(
            f"[source_id={c['source_id']}] {c['text']}" for c in quality_chunks
        ) if quality_chunks else ""

        web_context = "\n\n".join(
            f"[web_source: {r.url}] {r.title}. {r.snippet}"
            if hasattr(r, "url")
            else f"[web_source: {r.get('url', '')}] {r.get('title', '')}. {r.get('snippet', '')}"
            for r in web_results
        ) if web_results else ""

        if not doc_context and not web_context:
            return {
                "answer": "No relevant source material found in indexed documents or web search.",
                "key_points": [],
                "citation_ids": [],
                "limitations": ["No relevant context retrieved and web search returned no results."],
                "refused": False,
                "llm_used": False,
            }

        if not self._has_llm:
            result = self._fallback_web_answer(query, retrieved_chunks, citations, web_results, answer_mode=answer_mode)
            result["llm_used"] = False
            return result

        context_blob = ""
        if doc_context:
            context_blob += f"--- Indexed Documents ---\n{doc_context}\n\n"
        if web_context:
            context_blob += f"--- Web Sources ---\n{web_context}\n\n"

        user_prompt = (
            f"Question: {query}\n\n"
            f"Context (use ONLY this — do not use outside knowledge):\n{context_blob}"
        )

        try:
            payload = self._call_llm_with_retry(
                system_prompt=get_system_prompt(mode=answer_mode, web_augmented=True),
                user_prompt=user_prompt,
                answer_mode=answer_mode,
            )
            return {
                "answer": payload.get("answer", ""),
                "key_points": payload.get("key_points", []),
                "citation_ids": payload.get("citation_ids", []),
                "web_sources_used": payload.get("web_sources_used", []),
                "limitations": payload.get("limitations", []),
                "refused": False,
                "llm_used": True,
            }
        except Exception as e:
            logger.exception("LLM call failed after retry (web): %s", e)
            result = self._fallback_web_answer(query, retrieved_chunks, citations, web_results, answer_mode=answer_mode)
            result["llm_used"] = False
            result["limitations"].append(f"AI synthesis unavailable ({type(e).__name__}); showing raw excerpts.")
            return result

    # ── _fallback_answer() ─────────────────────────────────────────────────────
    def _fallback_answer(
        self,
        _query: str,
        retrieved_chunks: list[dict[str, Any]],
        citations: list[dict[str, str]],
        answer_mode: str = "medium",  # noqa: ARG002
    ) -> dict[str, Any]:
        import re as _re

        cleaned: list[dict[str, str]] = []
        financial_numbers: list[str] = []
        key_points: list[str] = []

        for chunk in retrieved_chunks[:6]:
            text = chunk["text"].replace("\n", " ").strip()
            text = _re.sub(r"\s+", " ", text).strip()
            sid = chunk["source_id"]
            if len(text) < 20:
                continue
            cleaned.append({"text": text, "sid": sid})

            nums = _re.findall(
                r"(?:revenue|profit|ebitda|margin|growth|income|sales|earnings|capex|debt|net worth)"
                r"[^.]*?(?:INR|USD|\$|₹|Rs\.?)?\s*[\d,.]+\s*(?:trillion|billion|million|crore|lakh|%|bps)?",
                text,
                _re.IGNORECASE,
            )
            for n in nums[:2]:
                financial_numbers.append(f"{n.strip()} [{sid}]")

            first = text.split(". ")[0] if ". " in text[:200] else text[:120]
            key_points.append(f"{first} [{sid}]")

        citation_ids = [item["source_id"] for item in citations[:6]]

        doc_findings = []
        for c in cleaned[:4]:
            excerpt = c["text"][:400] + ("..." if len(c["text"]) > 400 else "")
            doc_findings.append(f"> **[{c['sid']}]**\n> {excerpt}")

        answer = (
            f"## Document Excerpts\n\n"
            f"*AI synthesis is currently unavailable. Showing the most relevant passages from indexed documents.*\n\n"
            + "\n\n".join(doc_findings)
        )
        if financial_numbers:
            answer += "\n\n## Extracted Figures\n\n" + "\n".join(f"- {f}" for f in financial_numbers[:6])

        return {
            "answer": answer,
            "key_points": key_points[:6],
            "citation_ids": citation_ids,
            "limitations": ["AI synthesis unavailable — configure GOOGLE_API_KEY for full analysis."],
            "refused": False,
        }

    # ── _fallback_web_answer() ─────────────────────────────────────────────────
    def _fallback_web_answer(
        self,
        _query: str,
        retrieved_chunks: list[dict[str, Any]],
        citations: list[dict[str, str]],
        web_results: list,
        answer_mode: str = "medium",  # noqa: ARG002
    ) -> dict[str, Any]:
        import re as _re

        key_points: list[str] = []
        doc_entries: list[dict[str, str]] = []
        web_entries: list[dict[str, str]] = []

        for chunk in retrieved_chunks[:4]:
            text = _re.sub(r"\s+", " ", chunk["text"].replace("\n", " ")).strip()
            if len(text) < 20:
                continue
            sid = chunk["source_id"]
            doc_entries.append({"text": text, "sid": sid})
            key_points.append((text.split(". ")[0] if ". " in text[:200] else text[:120]) + f" [{sid}]")

        for r in web_results[:3]:
            snippet = r.snippet if hasattr(r, "snippet") else r.get("snippet", "")
            title = r.title if hasattr(r, "title") else r.get("title", "")
            url = r.url if hasattr(r, "url") else r.get("url", "")
            web_entries.append({"snippet": snippet, "title": title, "url": url})
            key_points.append(f"[Web] {title}")

        sections = ["## Document Excerpts\n\n*AI synthesis unavailable — showing raw excerpts.*\n"]
        for d in doc_entries:
            sections.append(f"> **[{d['sid']}]**\n> {d['text'][:400]}")
        if web_entries:
            sections.append("## Web Context\n")
            for w in web_entries:
                sections.append(f"- **[{w['title']}]({w['url']})**: {w['snippet'][:200]}")

        return {
            "answer": "\n\n".join(sections),
            "key_points": key_points[:8],
            "citation_ids": [item["source_id"] for item in citations[:6]],
            "limitations": ["AI synthesis unavailable — configure GOOGLE_API_KEY for full analysis."],
            "refused": False,
        }
