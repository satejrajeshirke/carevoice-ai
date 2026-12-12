"""Medical-advice guardrails and PII redaction for UK GDPR-aligned logging."""

from __future__ import annotations

import re


MEDICAL_ADVICE_PATTERNS = re.compile(
    r"\b(diagnose|diagnosis|what medicine|which pill|dosage|prescribe|chest pain|bleeding|emergency|heart attack|stroke)\b",
    re.IGNORECASE,
)

EMAIL_RX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RX = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3,5}\)?[-.\s]?)\d{3,4}[-.\s]?\d{3,4}\b")


def is_medical_or_emergency(text: str) -> bool:
    return bool(MEDICAL_ADVICE_PATTERNS.search(text))


def redact_pii(text: str) -> str:
    text = EMAIL_RX.sub("[EMAIL]", text)
    text = PHONE_RX.sub("[PHONE]", text)
    return text
