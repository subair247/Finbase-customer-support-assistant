from app.ingestion.preprocessor import (
    extract_category,
    extract_policy_code,
    extract_section_heading,
    normalize_currency_and_symbols,
)


def test_normalize_currency_fixes_rupee_glyph():
    raw = "Minimum FD is ■1,000 and max is ■ 50,00,000.\n\n\n\nEnd."
    cleaned = normalize_currency_and_symbols(raw)
    assert "₹1,000" in cleaned
    assert "₹50,00,000" in cleaned
    assert "■" not in cleaned


def test_extract_metadata():
    text = "Policy Code: FB-POL-PL-2026-V4\nSection 4.2 Foreclosure Charges"
    assert extract_policy_code(text, "sample_5.pdf") == "FB-POL-PL-2026-V4"
    assert extract_category("sample_5.pdf") == "personal_loans"
    assert "Section 4.2" in extract_section_heading(text)