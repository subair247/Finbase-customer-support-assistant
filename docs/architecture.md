# FinBase Customer Support Assistant — System Architecture

## How the System Works (Overview)

The FinBase Customer Support Assistant answers customer questions using **only** FinBase's 6 official policy documents (Fixed Deposits, UPI & Payments, Credit Cards, Savings Accounts, Personal Loans, and KYC & Security). Instead of letting an AI model guess policies from memory, the app searches the exact policy sections first, checks how relevant they are, and only then asks Gemini to write a grounded answer with page and section citations.

## Layered Architecture Diagram

```mermaid
flowchart TB
    classDef ui fill:#1d4ed8,stroke:#1e3a8a,stroke-width:3px,color:#ffffff,font-weight:bold
    classDef api fill:#0f766e,stroke:#115e59,stroke-width:3px,color:#ffffff,font-weight:bold
    classDef guard fill:#b45309,stroke:#78350f,stroke-width:2px,color:#ffffff
    classDef rag fill:#4338ca,stroke:#312e81,stroke-width:2px,color:#ffffff
    classDef store fill:#0369a1,stroke:#0c4a6e,stroke-width:3px,color:#ffffff
    classDef llm fill:#7e22ce,stroke:#581c87,stroke-width:3px,color:#ffffff
    classDef eval fill:#15803d,stroke:#14532d,stroke-width:2px,color:#ffffff

    subgraph L1["1. User Interface Layer (React + Vite)"]
        direction LR
        UI["Chat Interface<br/>Questions, Streaming Answers & Citations"]:::ui
        DASH["Evaluation Dashboard<br/>Precision, Recall, MRR & Latency"]:::eval
    end

    subgraph L2["2. API & Protection Layer (FastAPI)"]
        direction LR
        ROUTES["REST & SSE Endpoints<br/>/api/chat, /api/chat/stream, /api/ingest"]:::api
        SEC["Security & Rate Limiter<br/>Input Cleanup, Prompt-Injection Guard & 20 req/min"]:::guard
        CACHE["Cache & Session State<br/>TTL Query Cache, Isolated History & Request Dedup"]:::guard
        OBS["Observability & Cost Tracker<br/>JSON Logs, Token Budget & Est. Cost"]:::guard
    end

    subgraph L3["3. Document Ingestion Pipeline (Offline / Background)"]
        direction LR
        DOCS[("6 FinBase Policy PDFs<br/>+ DOCX / TXT / MD")]:::store
        PREP["Loader & Preprocessor<br/>Table Extraction & Rupee Fix"]:::rag
        CHUNK["Chunker & SHA-256 Manifest<br/>700/100 Split, Zero Duplicates"]:::rag
    end

    subgraph L4["4. Knowledge Stores (Persistent Disk)"]
        direction LR
        CHROMA[("ChromaDB Vector Store<br/>966 Policy Chunks")]:::store
        BM25[("BM25 Keyword Index<br/>Exact Codes, Limits & Fees")]:::store
    end

    subgraph L5["5. Hybrid Retrieval & Grounding Engine"]
        direction LR
        RW["Query Rewriter<br/>Resolves Follow-Up Pronouns"]:::rag
        HYB["Hybrid Search (RRF)<br/>Vector + BM25 Fusion"]:::rag
        RR["CrossEncoder Reranker<br/>Selects Best Policy Chunks"]:::rag
        GATE{"Relevance Gate<br/>Enough Evidence?"}:::guard
    end

    subgraph L6["6. Generation & Verification Layer"]
        direction LR
        GEMINI["Gemini API<br/>Timeout, Backoff & Streaming"]:::llm
        CHECK["Refusal & Citation Builder<br/>Grounded vs Not in Policy Badge"]:::api
    end

    UI -->|"Sends customer question"| ROUTES
    DASH -->|"Loads metrics"| ROUTES
    ROUTES --> SEC --> CACHE
    CACHE -->|"Cache Hit (Instant)"| UI
    CACHE -->|"Cache Miss"| RW
    ROUTES -.->|"Logs every step"| OBS

    DOCS --> PREP --> CHUNK
    CHUNK -->|"Idempotent Upsert"| CHROMA
    CHUNK -->|"Rebuild Index"| BM25

    RW --> HYB
    CHROMA --> HYB
    BM25 --> HYB
    HYB --> RR --> GATE

    GATE -->|"No (Low relevance)"| CHECK
    GATE -->|"Yes (Grounded context)"| GEMINI
    GEMINI --> CHECK
    CHECK -->|"Answer + Sources + Confidence"| UI
```

## Step-by-Step Request Flow (Plain English)

1. **You ask a question in React:** Your message is sent to the FastAPI backend over streaming SSE (`/api/chat/stream`), with an automatic fallback to standard JSON (`/api/chat`).
2. **Safety & speed checks run first:** The backend cleans the input, blocks obvious prompt-injection attempts, enforces per-IP rate limiting, checks if this exact question is already cached, and keeps your conversation history completely isolated by `conversation_id`.
3. **Your question is refined for search:** If it's a follow-up (like *"What about after 24 months?"*), the query rewriter turns it into a clear standalone search query.
4. **Two search engines work together:** ChromaDB finds meaning-based matches (`all-MiniLM-L6-v2` embeddings), while BM25 finds exact keyword matches (like error codes `U69` or loan slabs `PL-MICRO`). Reciprocal Rank Fusion merges both lists.
5. **The best passages are reranked:** A CrossEncoder model re-scores the top candidates so the most relevant policy sections float to the top, trimmed to stay inside the token budget.
6. **Grounded answer or honest refusal:** If there isn't enough evidence — or if Gemini itself says the policy doesn't cover the topic (like a 30-year home loan) — the assistant refuses cleanly and marks the badge **`Not in policy`**. Otherwise, Gemini answers strictly from the retrieved context and attaches clickable document/section/page citations.

## Why Ingestion Is Reliable

- **Rupee symbol cleanup:** FinBase PDFs sometimes extract `₹` as `■` or `I` before numbers (for example `I1,000`). The preprocessor normalizes these back to `₹` before indexing so numerical answers stay accurate.
- **Zero duplicate chunks:** Each file's SHA-256 hash is saved in `data/manifest.json`. Re-running ingestion skips unchanged files automatically, and deterministic chunk IDs prevent duplicate entries inside ChromaDB across the 6 PDFs (**966 unique chunks**).
- **Table preservation:** `pdfplumber` appends structured table rows alongside PyMuPDF text so fee slabs and SLA matrices remain searchable.

## How the 10 AI System Design Concepts Fit In

| # | Concept | Where It Lives | What It Solves |
| --- | --- | --- | --- |
| 01 | **Rate limiting** | `backend/app/system/rate_limiter.py` | Stops spam/abuse from exhausting the Gemini API quota |
| 02 | **Retry & fault tolerance** | `backend/app/system/retry.py` | Handles timeouts and temporary API glitches with exponential backoff |
| 03 | **Caching** | `backend/app/system/cache.py` | Returns repeated queries and embeddings instantly with lower cost |
| 04 | **Async processing** | `backend/app/api/chat.py`, `ingest.py` | Keeps the API responsive with SSE streaming and background ingestion |
| 05 | **Scalability** | Stateless API + Docker Compose | Ready to move to Redis + managed vector DB without rewriting RAG logic |
| 06 | **Token & cost management** | `backend/app/system/cost_tracker.py` | Caps context tokens and estimates USD cost per query |
| 07 | **Observability** | `backend/app/system/logger.py` | Emits structured JSON logs with latency, scores, and errors |
| 08 | **Security & isolation** | `backend/app/system/security.py` | Blocks prompt injection, validates inputs, isolates session history |
| 09 | **Idempotency & state** | `ingestion/pipeline.py`, `session_state.py` | Prevents duplicate chunks on re-ingest and duplicate retried requests |
| 10 | **Evaluation & testing** | `evaluation/`, `tests/`, `EvalDashboard.jsx` | Measures `Precision@4`, `Recall@4`, `MRR`, groundedness, and API health |

## Scaling Roadmap

If traffic grows beyond a single free-tier server, three clean swaps scale the system horizontally without changing the core RAG code:
- **Vector Store:** Replace local disk ChromaDB with a managed vector database (such as Qdrant, Pinecone, or pgvector).
- **Cache & Sessions:** Move the in-memory TTL cache and `session_state.py` store to Redis so multiple API workers share state.
- **Ingestion Jobs:** Put a task queue (such as Celery or RQ) behind `POST /api/ingest` for large batch uploads.