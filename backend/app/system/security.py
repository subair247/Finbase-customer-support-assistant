import re

from app.config import get_settings

settings = get_settings()

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+|previous\s+|above\s+)?instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+|previous\s+)?(rules|instructions|prompt)", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|hidden\s+instructions|api\s*key)", re.IGNORECASE),
    re.compile(r"act\s+as\s+(if\s+you\s+are\s+)?(an?\s+)?unrestricted|jailbreak|dan\s+mode", re.IGNORECASE),
    re.compile(r"forget\s+(everything|all\s+prior\s+instructions)", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
]

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

def sanitize_input(text: str) -> str:
    """Strip unsafe control characters and normalize whitespace."""
    cleaned = _CONTROL_CHARS.sub("", text).strip()
    if len(cleaned) > settings.max_question_chars:
        raise ValueError(f"Question exceeds maximum length of {settings.max_question_chars} characters.")
    if not cleaned:
        raise ValueError("Question cannot be empty.")
    return cleaned

def detect_prompt_injection(text: str) -> bool:
    """Return True if input matches known prompt-injection heuristics."""
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)

def sanitize_conversation_id(conversation_id: str | None) -> str | None:
    """Allow only safe alphanumeric, dash, and underscore IDs to prevent path/key injection."""
    if not conversation_id:
        return None
    cleaned = conversation_id.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", cleaned):
        raise ValueError("Invalid conversation_id format.")
    return cleaned