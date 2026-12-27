from app.rag import hybrid_retriever


def test_hybrid_retrieve_merges_and_ranks(monkeypatch):
    monkeypatch.setattr(
        hybrid_retriever.vector_store,
        "search",
        lambda q, top_k=10: [
            {"id": "a", "text": "FD min ₹1,000", "metadata": {"document": "sample_1.pdf"}, "vector_score": 0.9, "score": 0.9},
            {"id": "b", "text": "UPI limit ₹1,00,000", "metadata": {"document": "sample_2.pdf"}, "vector_score": 0.5, "score": 0.5},
        ],
    )
    monkeypatch.setattr(
        hybrid_retriever.bm25_store,
        "search",
        lambda q, top_k=10: [
            {"id": "a", "text": "FD min ₹1,000", "metadata": {"document": "sample_1.pdf"}, "bm25_score": 1.0, "score": 1.0},
            {"id": "c", "text": "Error code U69 NPCI timeout", "metadata": {"document": "sample_2.pdf"}, "bm25_score": 0.7, "score": 0.7},
        ],
    )

    results = hybrid_retriever.hybrid_retrieve("FD min", candidate_k=5)
    assert results[0]["id"] == "a"
    assert {r["id"] for r in results} == {"a", "b", "c"}