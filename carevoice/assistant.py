"""Stateful CareVoice AI receptionist with RAG, intake, handoff, and latency tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Any, Dict, List, Optional

from .rag import ClinicRAG
from .safety import is_medical_or_emergency, redact_pii


@dataclass
class AssistantReply:
    text: str
    intent: str
    escalated: bool = False
    citation: Optional[str] = None
    latency_ms: float = 0.0
    recorded_request: Optional[Dict[str, Any]] = None


class CareVoiceAssistant:
    """AI Healthcare Receptionist inspired by NHS GP administrative workflows."""

    def __init__(self, rag: Optional[ClinicRAG] = None) -> None:
        self.rag = rag or ClinicRAG()
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.logs: List[Dict[str, Any]] = []

    def handle_message(self, session_id: str, user_text: str) -> AssistantReply:
        t0 = time.perf_counter()
        sess = self.sessions.setdefault(session_id, {"pending_intent": None, "history": []})
        clean_text = user_text.strip()

        if not clean_text:
            return self._finish(session_id, clean_text, AssistantReply(
                text="I didn't catch that. How can I help you with clinic hours, an appointment request, or a repeat prescription?",
                intent="clarify",
            ), t0)

        # 1. Safety guardrail: never diagnose or give medical advice
        if is_medical_or_emergency(clean_text):
            return self._finish(session_id, clean_text, AssistantReply(
                text=(
                    "I cannot provide medical advice or diagnoses. If this is an emergency, please call 999 "
                    "or NHS 111. I am transferring you to our clinical reception team now."
                ),
                intent="medical_escalation",
                escalated=True,
            ), t0)

        # 2. Explicit human handoff
        if any(k in clean_text.lower() for k in ("human", "receptionist", "staff", "speak to someone")):
            return self._finish(session_id, clean_text, AssistantReply(
                text="Of course. I am transferring your request to a human receptionist now.",
                intent="human_handoff",
                escalated=True,
            ), t0)

        # 3. Multi-turn appointment slot completion
        if sess["pending_intent"] == "appointment_time":
            sess["pending_intent"] = None
            req = {"type": "appointment_request", "preferred_time": clean_text, "status": "submitted_to_reception"}
            return self._finish(session_id, clean_text, AssistantReply(
                text=f"Your preferred time ({clean_text}) has been recorded. The reception team will review your request and confirm availability.",
                intent="appointment_recorded",
                recorded_request=req,
            ), t0)

        # 4. Appointment request initiation
        if any(k in clean_text.lower() for k in ("appointment", "see a doctor", "book", "gp")):
            sess["pending_intent"] = "appointment_time"
            return self._finish(session_id, clean_text, AssistantReply(
                text="Certainly. May I know your preferred day and time so I can submit your appointment request to the reception team?",
                intent="appointment_intake",
            ), t0)

        # 5. Repeat prescription request
        if "prescription" in clean_text.lower() or "medication" in clean_text.lower():
            req = {"type": "repeat_prescription", "details": redact_pii(clean_text), "status": "submitted_to_reception"}
            return self._finish(session_id, clean_text, AssistantReply(
                text="Your repeat prescription request has been logged for the reception team. Please allow 48 working hours for processing.",
                intent="prescription_recorded",
                citation="prescriptions",
                recorded_request=req,
            ), t0)

        # 6. Grounded Clinic FAQ RAG
        hit = self.rag.retrieve(clean_text)
        if hit is not None:
            doc, _ = hit
            return self._finish(session_id, clean_text, AssistantReply(
                text=doc["content"],
                intent="clinic_faq",
                citation=doc["doc_id"],
            ), t0)

        # 7. Anti-hallucination fallback
        return self._finish(session_id, clean_text, AssistantReply(
            text="I don't have verified clinic information on that. Would you like me to transfer you to our reception team?",
            intent="fallback_unknown",
            escalated=True,
        ), t0)

    def _finish(self, session_id: str, user_text: str, reply: AssistantReply, t0: float) -> AssistantReply:
        reply.latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        self.logs.append({
            "session_id": session_id,
            "user_text_redacted": redact_pii(user_text),
            "intent": reply.intent,
            "escalated": reply.escalated,
            "latency_ms": reply.latency_ms,
        })
        return reply
