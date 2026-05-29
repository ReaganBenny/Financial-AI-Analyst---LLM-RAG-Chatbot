from __future__ import annotations

import hashlib
import logging
import math
import re
import time
from typing import Iterable

import requests as _requests

from app.core.config import Settings

logger = logging.getLogger(__name__)

_BATCH_SIZE = 50          # Google: 1 quota token per batch of up to 50 texts
_MAX_RETRIES = 4
_RETRY_BASE_WAIT = 5.0

OLLAMA_BASE_URL = "http://localhost:11434"


class QuotaExhaustedError(RuntimeError):
    """Raised when the Google embedding API daily quota is exhausted."""


class EmbeddingClient:
    """Embedding client with three-tier priority:

    1. Ollama local model (zero API quota, zero Mac overhead — runs as native service)
       Set EMBEDDING_PROVIDER=ollama and OLLAMA_EMBEDDING_MODEL=<model> in .env
    2. Google Gemini embedding API (EMBEDDING_PROVIDER=google, default)
       Raises QuotaExhaustedError when daily limit is hit → vector stores fall back to BM25
    3. Hash embedding fallback (no API key / both providers unavailable)
    """

    def __init__(self, settings: Settings, fallback_dimensions: int = 256) -> None:
        self._settings = settings
        self._dimensions = fallback_dimensions
        self._google_client = None
        self._embed_cfg = None
        self._ollama_model: str | None = None

        import os
        provider = os.getenv("EMBEDDING_PROVIDER", "google").lower()

        if provider == "ollama":
            self._init_ollama()
        else:
            self._init_google()

    # ── Provider init ──────────────────────────────────────────────────────────

    def _init_ollama(self) -> None:
        import os
        model = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        try:
            resp = _requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
            if resp.ok:
                self._ollama_model = model
                # Detect dimensions from a test embedding
                test = self._ollama_embed_batch(["ping"])
                if test:
                    self._dimensions = len(test[0])
                logger.info(
                    "Ollama embedding client ready (model=%s, dim=%d)",
                    model, self._dimensions,
                )
            else:
                logger.warning("Ollama server responded with %d — falling back to Google", resp.status_code)
                self._init_google()
        except Exception as exc:
            logger.warning("Ollama not reachable (%s) — falling back to Google", exc)
            self._init_google()

    def _init_google(self) -> None:
        if not self._settings.google_api_key:
            return
        try:
            from google import genai
            from google.genai import types as _gtypes
            self._google_client = genai.Client(api_key=self._settings.google_api_key)
            self._embed_cfg = _gtypes.EmbedContentConfig(
                output_dimensionality=self._dimensions
            )
            logger.info(
                "Google embedding client initialised (model=%s, dim=%d)",
                self._settings.embedding_model, self._dimensions,
            )
        except ImportError:
            logger.warning("google-genai not installed — using hash embeddings")
        except Exception as exc:
            logger.warning("Failed to create Google embedding client: %s", exc)

    # ── Public API ─────────────────────────────────────────────────────────────

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        text_list = [t.strip() for t in texts]
        if not text_list:
            return []
        if self._ollama_model:
            return self._embed_ollama(text_list)
        if self._google_client:
            return self._embed_google_batched(text_list)
        return [self._hash_embedding(t) for t in text_list]

    @property
    def dimensions(self) -> int:
        return self._dimensions

    # ── Ollama embedding ────────────────────────────────────────────────────────

    def _embed_ollama(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float]] = []
        for i in range(0, len(texts), _BATCH_SIZE):
            results.extend(self._ollama_embed_batch(texts[i : i + _BATCH_SIZE]))
        return results

    def _ollama_embed_batch(self, texts: list[str]) -> list[list[float]]:
        resp = _requests.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": self._ollama_model, "input": texts},
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        # Ollama returns {"embeddings": [[...], [...]]}
        return [list(map(float, e)) for e in data["embeddings"]]

    # ── Google batched embedding ────────────────────────────────────────────────

    def _embed_google_batched(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), _BATCH_SIZE):
            out.extend(self._embed_batch_with_retry(texts[i : i + _BATCH_SIZE]))
        return out

    def _embed_batch_with_retry(self, texts: list[str]) -> list[list[float]]:
        wait = _RETRY_BASE_WAIT
        last_exc: Exception | None = None
        for attempt in range(_MAX_RETRIES):
            try:
                kwargs: dict = {
                    "model": self._settings.embedding_model,
                    "contents": texts,
                }
                if self._embed_cfg is not None:
                    kwargs["config"] = self._embed_cfg
                response = self._google_client.models.embed_content(**kwargs)
                return [list(e.values) for e in response.embeddings]
            except Exception as exc:
                last_exc = exc
                s = str(exc)
                is_daily = "PerDay" in s or ("RESOURCE_EXHAUSTED" in s and "PerDay" in s)
                is_transient = (
                    ("429" in s or "RESOURCE_EXHAUSTED" in s) and not is_daily
                ) or "503" in s or "UNAVAILABLE" in s

                if is_daily:
                    raise QuotaExhaustedError(
                        "Google embedding daily quota exhausted — BM25 fallback active"
                    ) from exc

                if is_transient and attempt < _MAX_RETRIES - 1:
                    suggested = _parse_retry_after(s)
                    actual_wait = max(wait, suggested)
                    logger.warning(
                        "Embedding transient error (attempt %d/%d) — retrying in %.0fs",
                        attempt + 1, _MAX_RETRIES, actual_wait,
                    )
                    time.sleep(actual_wait)
                    wait *= 2
                else:
                    raise

        raise QuotaExhaustedError("Embedding failed after all retries") from last_exc

    # ── Hash fallback ──────────────────────────────────────────────────────────

    def _hash_embedding(self, text: str) -> list[float]:
        vector = [0.0] * self._dimensions
        tokens = re.findall(r"[A-Za-z0-9_.%-]+", text.lower())
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self._dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign * (1.0 + digest[5] / 255.0)
        norm = math.sqrt(sum(v * v for v in vector))
        return [v / norm for v in vector] if norm else vector


def _parse_retry_after(error_str: str) -> float:
    m = re.search(r"retryDelay['\"]:\s*['\"](\d+)s['\"]", error_str)
    if m:
        return float(m.group(1))
    m = re.search(r"retry in (\d+(?:\.\d+)?)s", error_str)
    if m:
        return float(m.group(1))
    return 0.0
