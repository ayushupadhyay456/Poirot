"""
Turn an error message into a short "fingerprint", so the same kind of error always gets the same ID.

Numbers, IDs, and timestamps change every time, so we replace them first:
  "timeout after 30s (order #4821)"  and  "timeout after 45s (order #9013)"
  both become "timeout after <n>s (order #<n>)"  -> same fingerprint.
"""
import hashlib
import re

_PATTERNS = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<ts>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<hex>"),
    (re.compile(r"\b[0-9a-f]{12,}\b", re.I), "<hex>"),
    (re.compile(r"\b\d+(?:\.\d+)?"), "<n>"),
]


def _key_line(message):
    """The line that best describes the error."""
    lines = [line for line in message.splitlines() if line.strip()]
    if not lines:
        return ""
    if any("Traceback" in line for line in lines):
        return lines[-1]  # for a Python traceback, the last line names the exception
    return lines[0]


def normalize(message):
    text = _key_line(message).strip()
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return re.sub(r"\s+", " ", text)[:300]


def fingerprint(log_group, message):
    """Returns (short_id, normalized_text)."""
    normalized = normalize(message)
    digest = hashlib.sha256(f"{log_group}|{normalized}".encode()).hexdigest()[:12]
    return digest, normalized
