from typing import Any

from pydantic import BaseModel, Field

class SourceRef(BaseModel):
    document: str
    section: str
    page: int | None = None
    policy_code: str | None = None
    score: float | None = None

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    conversation_id: str | None = Field(default=None, max_length=128)
    request_id: str | None = Field(default=None, max_length=128)

class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0

class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceRef] = Field(default_factory=list)
    grounded: bool
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    conversation_id: str
    rewritten_query: str | None = None
    cached: bool = False
    latency_ms: float = 0.0
    usage: TokenUsage = Field(default_factory=TokenUsage)

class IngestResponse(BaseModel):
    status: str
    message: str
    files_processed: int = 0
    files_skipped: int = 0
    chunks_upserted: int = 0

class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    vector_store_chunks: int

class EvalSummaryResponse(BaseModel):
    available: bool
    timestamp: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    details: list[dict[str, Any]] = Field(default_factory=list)