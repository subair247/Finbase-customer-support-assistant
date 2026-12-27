import re
from typing import Any

POLICY_CODE_PATTERN = re.compile(r"\b(FB-[A-Z]+-[A-Z]+(?:-[A-Z]+)?-\d{4}-V\d+)\b")
SECTION_PATTERN = re.compile(
    r"(?:^|\n)\s*((?:Section|SECTION)\s+\d+(?:\.\d+)*[^\n]{0,80})"
)

KNOWN_CATEGORIES = {
    "sample_1.pdf": ("fixed_deposits_wealth", "FB-POL-FDW-2026-V3"),
    "sample_2.pdf": ("payments_upi", "FB-SOP-PAY-2026-V4"),
    "sample_3.pdf": ("credit_cards", "FB-POL-CC-2026-V5"),
    "sample_4.pdf": ("savings_banking", "FB-POL-SAV-2026-V3"),
    "sample_5.pdf": ("personal_loans", "FB-POL-PL-2026-V4"),
    "sample_6.pdf": ("kyc_security", "FB-POL-KYC-SEC-2026-V5"),
}

def normalize_currency_and_symbols(text: str) -> str:

    text = re.sub(r"[■□▪]\s*(?=\d)", "₹", text)
    text = re.sub(r"(?:(?<=^)|(?<=[\s(\[]))I\s*(?=\d[\d,]*(?:\.\d+)?\b)", "₹", text)
    text = re.sub(r"[^\S\r\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def extract_policy_code(text: str, filename: str) -> str:
    """Detect FinBase policy code from page text or known file mapping."""
    match = POLICY_CODE_PATTERN.search(text)
    if match:
        return match.group(1)
    if filename in KNOWN_CATEGORIES:
        return KNOWN_CATEGORIES[filename][1]
    return "UNKNOWN"

def extract_category(filename: str) -> str:
    """Return document category slug for filtering and citation clarity."""
    if filename in KNOWN_CATEGORIES:
        return KNOWN_CATEGORIES[filename][0]
    return "general"

def extract_section_heading(text: str, fallback: str = "General") -> str:
    """Extract the most prominent Section heading inside a chunk or page."""
    match = SECTION_PATTERN.search(text)
    if match:
        return match.group(1).strip(" :-")
    return fallback

def preprocess_pages(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Clean extracted pages and attach normalized FinBase metadata."""
    cleaned_pages: list[dict[str, Any]] = []
    current_section = "Overview"
    detected_policy = None

    for page_item in pages:
        source = page_item["source"]
        cleaned_text = normalize_currency_and_symbols(page_item["text"])
        if not cleaned_text:
            continue

        if detected_policy is None:
            detected_policy = extract_policy_code(cleaned_text, source)

        section_on_page = extract_section_heading(cleaned_text, fallback=current_section)
        current_section = section_on_page

        cleaned_pages.append(
            {
                "source": source,
                "page": page_item["page"],
                "text": cleaned_text,
                "category": extract_category(source),
                "policy_code": detected_policy,
                "section": current_section,
            }
        )

    return cleaned_pages