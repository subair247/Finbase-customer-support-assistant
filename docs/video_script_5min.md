# FinBase Customer Support Assistant — 5-Minute Walkthrough Script

## Quick Recording Checklist
- Backend running on `http://127.0.0.1:8000`
- Frontend running on `http://localhost:5173` (start on a clean Chat screen)
- Open `docs/architecture.md` preview in VS Code (`Ctrl+Shift+V`)
- Keep `backend/app/ingestion/preprocessor.py` and `backend/app/rag/chain.py` open in tabs
- Keep the **Evaluation Dashboard** tab ready

---

## 0:00–0:30 | Problem Statement
**Show on screen:** React Chat UI home screen (`http://localhost:5173`)

**Say:**
> "Hi everyone, I'm Mohammed Subair, and this is my FinBase AI Customer Support Assistant built with Retrieval-Augmented Generation. FinBase has six detailed policy PDFs covering Fixed Deposits, UPI and Payments, Credit Cards, Savings Accounts, Personal Loans, and KYC and Security. The goal wasn't to wrap an LLM in a chatbot — it was to make sure every answer is strictly grounded in FinBase's policy documents, cites exact sections and pages, and refuses to hallucinate when a policy doesn't exist."

---

## 0:30–1:15 | Architecture & System Design
**Show on screen:** Layered Mermaid diagram in `docs/architecture.md`

**Say:**
> "Here's the layered architecture. On top is a React and Vite frontend with live streaming answers and an Evaluation Dashboard. Requests hit a FastAPI backend protected by rate limiting, prompt-injection checks, TTL caching, and isolated per-session history. For retrieval, I combined dense vector search in ChromaDB with BM25 keyword search using Reciprocal Rank Fusion, then reranked the best passages with a CrossEncoder. Only after a relevance gate passes does Gemini generate a cited answer, wrapped with retry and timeout handling plus structured JSON logging."

---

## 1:15–2:00 | Preprocessing, Chunking & Idempotency
**Show on screen:** `backend/app/ingestion/preprocessor.py` and terminal ingestion output (`966` chunks)

**Say:**
> "During preprocessing, I discovered a subtle PDF bug: the rupee symbol `₹` was being extracted as `■` or capital `I` before numbers — turning ₹1,000 into `I1,000`. I added regex normalization to restore `₹`, extracted fee and SLA tables with `pdfplumber`, and attached policy code, category, section, and page metadata. Documents are split into 700-character chunks with 100-character overlap. To keep ingestion idempotent, a SHA-256 manifest skips unchanged files and deterministic chunk IDs prevent duplicate entries — giving 966 clean, deduplicated chunks across all six PDFs."

---

## 2:00–2:40 | Embeddings, Hybrid Retrieval & Safeguards
**Show on screen:** `backend/app/rag/chain.py`

**Say:**
> "For retrieval, I used `all-MiniLM-L6-v2` embeddings in persistent ChromaDB for semantic meaning, paired with BM25 so exact identifiers like UPI error code `U69` or loan slabs like `PL-MICRO` are never missed. Follow-up questions go through a query rewriter first. After reranking, I enforce a token budget and two hallucination safeguards: a relevance threshold gate before calling Gemini, and a refusal detector after generation that flips the badge to `Not in policy` whenever the model says the documents don't cover the topic."

---

## 2:40–3:20 | Automated Evaluation & Testing
**Show on screen:** **Evaluation Dashboard** tab + mention `pytest` result (`13 passed`)

**Say:**
> "I wrote 13 Pytest unit and API tests covering preprocessing, chunk deduplication, hybrid merging, prompt-injection blocking, session isolation, caching, and retry recovery — all passing. On the RAG evaluation harness, the 6-question smoke test across all six PDFs achieved 83% Precision@4, 83% Recall@4, 0.83 MRR, 81% answer correctness, 83% citation accuracy, 100% groundedness, and 0% hallucination rate with an average latency of around 3.6 seconds."

---

## 3:20–4:30 | Live Demo (5 Queries)
**Show on screen:** React Chat UI (`http://localhost:5173`)

Run these 5 queries live and briefly highlight the answer, `₹` formatting, citations, and badge:
1. **FD deposit:** `What is the minimum deposit for a FinBase Fixed Deposit?` *(point out `₹1,000` and `sample_1.pdf` citation)*
2. **UPI reversal:** `What is the standard daily UPI transaction limit and maximum number of outbound transactions per 24 hours?` *(point out cross-document citations from `sample_2.pdf` and `sample_4.pdf`)*
3. **Personal loan:** `What is the foreclosure charge on a personal loan before 24 months?` *(point out exact percentage + GST from `sample_5.pdf`)*
4. **Video KYC:** `What documents do I need for Video KYC?` *(point out `sample_6.pdf` citation)*
5. **Hallucination check:** `Can I get a 30-year home loan from FinBase?` *(point out clean refusal and no invented interest rate)*

---

## 4:30–5:00 | Challenges, Trade-offs & Future Work
**Show on screen:** `docs/architecture.md` Scaling Roadmap section

**Say:**
> "The biggest real-world challenges were the corrupted rupee glyphs in the PDFs and repeated FAQ sections competing with main policy tables during retrieval — fixing normalization and raising `candidate_k` / `top_k` helped significantly. For a single-instance assignment MVP, in-memory TTL caching and session history keep deployment simple. In production, I'd swap ChromaDB for a managed vector database like Qdrant or pgvector, move caching and session state to Redis, and put ingestion behind a dedicated worker queue. Thank you for watching!"