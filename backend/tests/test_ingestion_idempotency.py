from app.ingestion.chunker import chunk_pages, make_chunk_id

def test_deterministic_chunk_id_is_stable():
    id1 = make_chunk_id("sample_1.pdf", 3, 0, "FD minimum deposit is ₹1,000.")
    id2 = make_chunk_id("sample_1.pdf", 3, 0, "FD minimum deposit is ₹1,000.")
    id3 = make_chunk_id("sample_1.pdf", 3, 1, "FD minimum deposit is ₹1,000.")
    assert id1 == id2
    assert id1 != id3


def test_chunk_pages_deduplicates_exact_repeated_clauses():
    pages = [
        {"source": "sample_1.pdf", "page": 1, "text": "Repeated clause text.", "category": "fixed_deposits_wealth", "policy_code": "FB-POL-FDW-2026-V3", "section": "Section 1"},
        {"source": "sample_1.pdf", "page": 2, "text": "Repeated clause text.", "category": "fixed_deposits_wealth", "policy_code": "FB-POL-FDW-2026-V3", "section": "Section 2"},
    ]
    chunks = chunk_pages(pages)
    assert len(chunks) == 1