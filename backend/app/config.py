from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    """Central application configuration loaded from environment variables."""

    app_name: str = "FinBase Customer Support Assistant"
    app_version: str = "1.0.0"

    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"

    data_raw_dir: str = str(ROOT_DIR / "data" / "raw")
    data_processed_dir: str = str(ROOT_DIR / "data" / "processed")
    manifest_path: str = str(ROOT_DIR / "data" / "manifest.json")
    vector_db_path: str = str(ROOT_DIR / "vector_store")
    bm25_index_path: str = str(ROOT_DIR / "vector_store" / "bm25_index.pkl")
    eval_questions_path: str = str(
        ROOT_DIR / "backend" / "app" / "evaluation" / "test_questions.json"
    )
    eval_results_dir: str = str(
        ROOT_DIR / "backend" / "app" / "evaluation" / "results"
    )

    frontend_url: str = "http://localhost:5173"

    embedding_model: str = "all-MiniLM-L6-v2"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enable_reranker: bool = True
    enable_query_rewrite: bool = True
    chunk_size: int = 700
    chunk_overlap: int = 100
    top_k: int = 4
    candidate_k: int = 10
    min_relevance_score: float = 0.25
    max_context_tokens: int = 3000

    rate_limit_per_minute: int = 20
    cache_ttl_seconds: int = 600
    cache_max_size: int = 256
    llm_timeout_seconds: int = 20
    llm_max_retries: int = 3
    max_question_chars: int = 1000
    max_history_turns: int = 6

    input_cost_per_million: float = 0.075
    output_cost_per_million: float = 0.30

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_url.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]

@lru_cache
def get_settings() -> Settings:
    return Settings()