from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

# Force-load .env manually so we don't rely on python-dotenv being installed
_env_path = Path(__file__).resolve().parents[2] / ".env"
if _env_path.exists():
    with open(_env_path, "r", encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ[_k.strip()] = _v.strip()

@dataclass(frozen=True)
class Settings:
    app_name: str = "Financial RAG Analyst"
    app_env: str = os.getenv("APP_ENV", "development")

    google_api_key: str | None = os.getenv("GOOGLE_API_KEY")
    llm_provider: str = os.getenv("LLM_PROVIDER", "google")
    llm_model: str = os.getenv("LLM_MODEL", "models/gemini-2.5-flash-lite")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

    top_k: int = int(os.getenv("TOP_K", "6"))
    max_chunk_chars: int = int(os.getenv("MAX_CHUNK_CHARS", "1400"))
    chunk_overlap_chars: int = int(os.getenv("CHUNK_OVERLAP_CHARS", "180"))

    strict_guardrails: bool = os.getenv("STRICT_GUARDRAILS", "true").lower() == "true"
    max_answer_tokens: int = int(os.getenv("MAX_ANSWER_TOKENS", "2048"))

    web_search_enabled: bool = os.getenv("WEB_SEARCH_ENABLED", "true").lower() == "true"
    web_search_max_results: int = int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"))

    project_root: Path = Path(__file__).resolve().parents[2]

    @property
    def raw_data_dir(self) -> Path:
        return Path(os.getenv("RAW_DATA_DIR", str(self.project_root / "data" / "raw")))

    @property
    def processed_data_dir(self) -> Path:
        return Path(os.getenv("PROCESSED_DATA_DIR", str(self.project_root / "data" / "processed")))

    @property
    def index_path(self) -> Path:
        return Path(os.getenv("INDEX_PATH", str(self.project_root / "data" / "embeddings" / "index.jsonl")))

    @property
    def images_dir(self) -> Path:
        return Path(os.getenv("IMAGES_DIR", str(self.project_root / "data" / "images")))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
