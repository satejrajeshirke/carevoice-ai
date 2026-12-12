"""Grounded Clinic FAQ RAG with strict confidence threshold to prevent hallucinations."""

from __future__ import annotations

from collections import Counter
import math
import re
from typing import Dict, List, Optional, Tuple


DEFAULT_CLINIC_DOCS: List[Dict[str, str]] = [
    {
        "doc_id": "hours",
        "title": "Clinic Opening Hours",
        "content": "Oakwood GP Surgery is open Monday to Friday from 8:00 AM to 6:30 PM, and Saturday 9:00 AM to 12:30 PM. Closed on Sundays and bank holidays.",
    },
    {
        "doc_id": "prescriptions",
        "title": "Repeat Prescriptions Policy",
        "content": "Repeat prescription requests take 48 working hours to process. You can submit your medication name and preferred pharmacy here for the reception team.",
    },
    {
        "doc_id": "appointments",
        "title": "Appointment Booking Process",
        "content": "We collect your preferred day and time and forward your appointment request to our reception team, who will confirm availability.",
    },
    {
        "doc_id": "location",
        "title": "Clinic Address and Parking",
        "content": "Oakwood GP Surgery is located at 42 High Street, Oakwood. Free patient parking is available at the rear entrance.",
    },
]


STOPWORDS = {"what", "is", "the", "of", "are", "your", "a", "an", "in", "on", "at", "to", "for", "and", "or"}


def _tok(text: str) -> Counter[str]:
    return Counter(t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS)


def _cos(a: Counter[str], b: Counter[str]) -> float:
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


class ClinicRAG:
    def __init__(self, docs: Optional[List[Dict[str, str]]] = None, min_score: float = 0.15) -> None:
        self.docs = docs or DEFAULT_CLINIC_DOCS
        self.min_score = min_score
        self._vecs = [_tok(f"{d['title']} {d['content']}") for d in self.docs]

    def retrieve(self, query: str) -> Optional[Tuple[Dict[str, str], float]]:
        q_vec = _tok(query)
        best_doc = None
        best_score = 0.0
        for doc, vec in zip(self.docs, self._vecs):
            s = _cos(q_vec, vec)
            if s > best_score:
                best_score = s
                best_doc = doc
        if best_doc is not None and best_score >= self.min_score:
            return best_doc, round(best_score, 4)
        return None
