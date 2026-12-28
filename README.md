# FinBase AI Customer Support Assistant (RAG)

An AI-powered FinTech customer support assistant built with **Retrieval-Augmented Generation (RAG)**, **FastAPI**, **React + Vite**, **ChromaDB**, **BM25 hybrid search**, and the **Gemini API**.

Instead of acting as a generic chatbot wrapper around an LLM, the assistant answers customer questions using **only** FinBase's 6 official policy documents — attaching exact document, section, and page citations, and cleanly refusing when a question falls outside FinBase's policies.

- **Live App:** https://finbase-customer-support-assistant-nu.vercel.app
- **Backend Health:** https://finbase-customer-support-assistant-qoxq.onrender.com/health

## Knowledge Base Documents

All 6 official FinBase policy documents (effective October 1, 2026) are ingested into **966 deduplicated chunks**:

| File | Policy Code | Domain | Chunks |
| --- | --- | --- | --- |
| `sample_1.pdf` | `FB-POL-FDW-2026-V3` | Fixed Deposits & Wealth Products | 151 |
| `sample_2.pdf` | `FB-SOP-PAY-2026-V4` | Payments, UPI & Refund Settlement | 160 |
| `sample_3.pdf` | `FB-POL-CC-2026-V5` | Credit Cards Handbook | 180 |
| `sample_4.pdf` | `FB-POL-SAV-2026-V3` | Digital Savings Accounts & Banking | 161 |
| `sample_5.pdf` | `FB-POL-PL-2026-V4` | Personal Loans Master Policy | 162 |
| `sample_6.pdf` | `FB-POL-KYC-SEC-2026-V5` | KYC, Compliance & Security | 152 |

## System Architecture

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

    subgraph L3["3. Document Ingestion Pipeline"]
        direction LR
        DOCS[("6 FinBase Policy PDFs<br/>+ DOCX / TXT / MD")]:::store
        PREP["Loader & Preprocessor<br/>Table Extraction & Rupee Fix"]:::rag
        CHUNK["Chunker & SHA-256 Manifest<br/>700/100 Split, Zero Duplicates"]:::rag
    end

    subgraph L4["4. Persistent Knowledge Stores"]
        direction LR
        CHROMA[("ChromaDB Vector Store<br/>966 Policy Chunks")]:::store
        BM25[("BM25 Keyword Index<br/>Exact Codes, Limits & Fees")]:::store
    end

    subgraph L5["5. Hybrid Retrieval & Grounding Engine"]
        direction LR
        RW["Query Rewriter<br/>Resolves Follow-Up Questions"]:::rag
        HYB["Hybrid Search (RRF)<br/>Vector + BM25 Fusion"]:::rag
        RR["CrossEncoder Reranker<br/>Selects Best Policy Chunks"]:::rag
        GATE{"Relevance Gate<br/>Enough Evidence?"}:::guard
    end

    subgraph L6["6. Generation & Verification Layer"]
        direction LR
        GEMINI["Gemini API<br/>Timeout, Backoff & Streaming"]:::llm
        CHECK["Refusal & Citation Builder<br/>Grounded vs Not in Policy Badge"]:::api
    end

    UI -->|"Customer question"| ROUTES
    DASH -->|"Load metrics"| ROUTES
    ROUTES --> SEC --> CACHE
    CACHE -->|"Cache Hit (Instant)"| UI
    CACHE -->|"Cache Miss"| RW
    ROUTES -.->|"Structured logs"| OBS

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

## Key Features

### Core RAG Capabilities
- **Grounded Answers with Citations:** Every policy answer includes document name, section title, and page number (for example, `sample_5.pdf — Section 4.2, p. 8`).
- **Hybrid Search + Reranking:** Combines semantic search (`all-MiniLM-L6-v2` in ChromaDB) with exact keyword matching (`rank-bm25`) using Reciprocal Rank Fusion, then reranks candidates with `cross-encoder/ms-marco-MiniLM-L-6-v2`.
- **Follow-Up Understanding:** Rewrites context-dependent questions into standalone queries using isolated conversation memory.
- **Hallucination Safeguards:** Relevance threshold gate, strict grounded prompting, exact numerical preservation, refusal detection (`Not in policy` badge), and prompt-injection protection.
- **Multi-Format Ingestion:** Supports `.pdf`, `.docx`, `.txt`, and `.md` documents with structured table extraction via `pdfplumber`.
- **Live Streaming UI:** React + Vite chat interface using Server-Sent Events (SSE) with automatic fallback to standard JSON requests, plus suggested sample questions and an integrated **Evaluation Dashboard**.

### 10 Lightweight AI System Design Concepts Included
1. **Rate limiting:** Per-IP limit (`20/minute` default) on `/api/chat` via `slowapi` to protect API quota.
2. **Retry & fault tolerance:** Timeouts and exponential backoff via `tenacity` with graceful fallback responses.
3. **Caching:** Thread-safe SHA-256 normalized TTL caches for repeated queries and embeddings (`cachetools`).
4. **Async processing:** `async def` FastAPI routes, SSE streaming (`/api/chat/stream`), and background ingestion (`POST /api/ingest`).
5. **Scalability:** Stateless API architecture, persistent vector storage, modular RAG layers, and Docker Compose packaging.
6. **Token & cost management:** Context token cap (`MAX_CONTEXT_TOKENS`) plus per-query token and estimated USD cost tracking.
7. **Observability:** Single-line structured JSON logs recording request latency, retrieval scores, cache hits, tokens, and errors.
8. **Security & isolation:** Input length/character sanitization, prompt-injection detection, strict CORS, `.env` secrets, and isolated `conversation_id` memory.
9. **Idempotency & state:** SHA-256 file manifest (`data/manifest.json`), deterministic chunk IDs preventing duplicate ChromaDB entries, and `request_id` deduplication.
10. **Evaluation & testing:** Automated evaluation harness (`Precision@4`, `Recall@4`, `MRR`, Answer Correctness, Citation Accuracy, Groundedness, Hallucination Rate, Latency) + 13 passing Pytest tests.

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite 5, CSS3, Fetch + Server-Sent Events (SSE) |
| **Backend API** | Python 3.11, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings |
| **Document Processing** | PyMuPDF (`fitz`), `pdfplumber`, `python-docx`, LangChain Text Splitters |
| **Embeddings & Retrieval** | Gemini Embedding API `(models/text-embedding-004)`, ChromaDB `(persistent)`, rank-bm25 `(optional CrossEncoder reranker when ENABLE_RERANKER=true)`|
| **LLM** | Google Gemini API (`gemini-2.5-flash`) |
| **System Design Helpers** | `slowapi`, `tenacity`, `cachetools`, Python structured JSON `logging`, SHA-256 `hashlib` |
| **Testing & Deployment** | Pytest, `pytest-asyncio`, `httpx`, Docker, Docker Compose, Nginx |

## Real Issues Faced & How We Solved Them

| Issue | What Happened | How We Solved It |
| --- | --- | --- |
| **Corrupted rupee symbol (`₹`) in PDF extraction** | Amounts like `₹1,000`, `₹5,000`, and `₹25,000` extracted as `■1,000` or `I1,000` / `I25,000`. | Updated `normalize_currency_and_symbols()` in `backend/app/ingestion/preprocessor.py` to replace both `[■□▪]` and standalone `I` before digits with `₹`, then re-ran `python backend/scripts/ingest_docs.py --force`. |
| **Out-of-scope refusal showed a green `Grounded` badge** | When asked about a 30-year home loan, the LLM correctly refused to answer, but because personal loan chunks passed the vector threshold, the badge still displayed `Grounded`. | Added `_is_grounded_answer()` refusal detection in `backend/app/rag/chain.py` so refusal responses automatically set `grounded=False`, clear unrelated source chips, and display the amber **`Not in policy`** badge. |
| **Repeated FAQ sections crowded out policy tables** | Repeated operational clauses in later sections (`Section 20` and `Section 23`) filled all 4 retrieval slots, hiding core fee and comparison tables. | Increased retrieval breadth (`CANDIDATE_K=15`, `TOP_K=6`) in `.env` so key summary tables and clauses are retrieved together before reranking. |
| **Raw Markdown asterisks appeared in chat bubbles** | Gemini output like `* **Minimum Salary:**` displayed literally because the chat bubble renders plain text. | Added an explicit plain-text formatting rule in `backend/app/rag/prompt_templates.py` to use simple `-` bullets without `**` bold markers. |
| **Cross-document UPI answer flagged as `0% P@4` in eval** | On `Q02` (daily UPI limit), retrieval pulled `sample_4.pdf`, which also contains the `₹1,00,000` UPI limit, while `test_questions.json` listed only `sample_2.pdf`. | Verified the answer itself was accurate (`Grounded: Yes`) and documented the overlapping policy fact across `sample_2.pdf` and `sample_4.pdf` so expected docs can reflect both sources. |
| **Slow first query (~57.8s)** | The very first question after startup took nearly a minute before dropping to ~3.6–5.4 seconds on later queries. | Caused by lazy-loading the embedding and CrossEncoder models into CPU memory on first request; subsequent queries reuse the cached in-memory models. |
| **Render free-tier Out of Memory (512 MB)** | Installing `sentence-transformers` pulled in PyTorch, exceeding Render's 512 MB free RAM limit on startup, and Uvicorn needed `$PORT` binding. | Switched `embeddings.py` to Gemini's `models/text-embedding-004` API, lazy-imported `CrossEncoder`, removed `sentence-transformers` from `requirements.txt`, and updated `backend/Dockerfile` to bind `${PORT:-8000}`. |

## Project Structure

```text
finbase-customer-support-assistant/
├── data/
│   ├── raw/                  # 6 FinBase PDFs (sample_1.pdf .. sample_6.pdf)
│   ├── processed/            # Cleaned JSON snapshots (gitignored)
│   └── manifest.json         # SHA-256 hashes for idempotent ingestion
├── vector_store/             # Persistent ChromaDB + BM25 index (gitignored)
├── backend/
│   ├── app/
│   │   ├── api/              # health.py, chat.py, ingest.py, eval.py
│   │   ├── ingestion/        # loader.py, preprocessor.py, chunker.py, pipeline.py
│   │   ├── rag/              # embeddings, vector_store, bm25, hybrid, reranker, chain
│   │   ├── system/           # rate_limiter, retry, cache, cost_tracker, logger, security, session_state
│   │   ├── evaluation/       # test_questions.json (24 queries), metrics.py, run_eval.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── scripts/ingest_docs.py
│   ├── tests/                # 6 pytest suites (13 passing tests)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Header, ChatWindow, ChatMessage, ChatInput, SourceReferences,
│   │   │                     # LoadingIndicator, SuggestedQuestions, ErrorMessage, EvalDashboard
│   │   ├── services/api.js
│   │   ├── App.jsx
│   │   └── index.css
│   ├── Dockerfile
│   ├── vite.config.js
│   └── package.json
├── docs/
│   ├── architecture.md
│   └── video_script_5min.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Setup & Running Locally

### 1. Configure Environment Variables
```powershell
Copy-Item .env.example .env
Copy-Item frontend/.env.example frontend/.env
```
Open `.env` and add your Gemini API key to `LLM_API_KEY`.

Key variables:
- `LLM_API_KEY` — Your Gemini API key (required)
- `LLM_MODEL` — Default `gemini-2.5-flash`
- `VECTOR_DB_PATH` — Persistent ChromaDB directory (`./vector_store`)
- `FRONTEND_URL` — Allowed CORS origin (`http://localhost:5173`)
- `CHUNK_SIZE` / `CHUNK_OVERLAP` — `700` / `100`
- `TOP_K` / `CANDIDATE_K` — `6` / `15` (recommended)

### 2. Install & Run Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# Ingest all 6 FinBase PDFs (idempotent)
python backend/scripts/ingest_docs.py

# Start FastAPI server
uvicorn app.main:app --app-dir backend --reload --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Install & Run Frontend
Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Run with Docker Compose
```powershell
docker compose up --build
```
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` and `/health` | Returns server status, version, and total ChromaDB chunk count |
| `POST` | `/api/chat` | Accepts `{ question, conversation_id?, request_id? }` and returns grounded answer, citations, confidence, latency, and token usage |
| `POST` | `/api/chat/stream` | Streams Server-Sent Events (`token`, `done`, `error`) for real-time responses |
| `POST` | `/api/ingest?force=false` | Runs idempotent document ingestion in the background and clears stale cache entries |
| `GET` | `/api/eval/results` | Returns the latest saved evaluation report JSON for the Evaluation Dashboard |

## Testing & Evaluation Results

```powershell
# Run unit & API tests
pytest backend/tests

# Run RAG evaluation harness and populate the Evaluation Dashboard
python backend/app/evaluation/run_eval.py
```

- **Automated Tests:** `13 passed` across preprocessing, deterministic chunk deduplication, hybrid retrieval fusion, prompt-injection & session isolation, TTL cache & retry recovery, and FastAPI endpoints.
- **6-Question Smoke Evaluation (one per PDF):**

| Metric | Score |
| --- | --- |
| Precision@4 | `83%` |
| Recall@4 | `83%` |
| MRR | `0.83` |
| Answer Correctness | `81%` |
| Citation Accuracy | `83%` |
| Groundedness | `100%` |
| Hallucination Rate | `0%` |
| Average Latency | `3658 ms` |

*(Run `run_eval.py` against all 24 questions in `backend/app/evaluation/test_questions.json` to generate full benchmark results before final submission.)*

## Deployment & Future Scaling
- **Frontend:** Deploy `frontend/` to Vercel or Netlify and set `VITE_API_BASE_URL` to your deployed backend URL.
- **Backend:** Deploy `backend/` to Render (or any Docker host) with a persistent disk mounted for `VECTOR_DB_PATH` and `FRONTEND_URL` set to your live frontend URL.
- **Scaling path:** Move ChromaDB to a managed vector DB (Qdrant, Pinecone, or pgvector), replace in-memory cache/session storage with Redis, and move bulk ingestion to a worker queue.

## Documentation
- `docs/architecture.md` — Layered architecture diagram, plain-English request flow, and scaling roadmap
- `docs/video_script_5min.md` — Timed 5-minute walkthrough script for the assignment submission video