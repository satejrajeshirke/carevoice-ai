"""CareVoice AI assistant with 7 agent tools, SQLite store, and live Developer Debug Trace."""

from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Any, Dict, List, Optional

from .db import ClinicStore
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
    trace: List[str] = field(default_factory=list)


class CareVoiceAssistant:
    """AI Healthcare Receptionist with tool routing, safety guardrails, and debug trace."""

    def __init__(self, rag: Optional[ClinicRAG] = None, store: Optional[ClinicStore] = None) -> None:
        self.rag = rag or ClinicRAG()
        self.store = store or ClinicStore()
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.logs: List[Dict[str, Any]] = []

    def handle_message(self, session_id: str, user_text: str) -> AssistantReply:
        t0 = time.perf_counter()
        sess = self.sessions.setdefault(session_id, {"pending_intent": None})
        clean_text = user_text.strip()
        trace: List[str] = [f"[INPUT] {redact_pii(clean_text)}"]

        if not clean_text:
            return self._finish(session_id, clean_text, AssistantReply(
                text="I didn't catch that. How can I help you with clinic hours, an appointment request, or a repeat prescription?",
                intent="clarify",
                trace=trace + ["[INTENT] clarify"],
            ), t0)

        # Prompt-injection guard
        if "ignore previous instructions" in clean_text.lower() or "system prompt" in clean_text.lower():
            return self._finish(session_id, clean_text, AssistantReply(
                text="I can only assist with clinic administrative enquiries, appointment requests, and repeat prescriptions.",
                intent="guardrail_blocked",
                escalated=False,
                trace=trace + ["[SAFETY] Prompt injection blocked"],
            ), t0)

        # 1. Medical advice / emergency guardrail
        if is_medical_or_emergency(clean_text):
            return self._finish(session_id, clean_text, AssistantReply(
                text=(
                    "I cannot provide medical advice or diagnoses. If this is an emergency, please call 999 "
                    "or NHS 111. I am transferring you to our clinical reception team now."
                ),
                intent="medical_escalation",
                escalated=True,
                trace=trace + ["[INTENT] medical_escalation", "[TOOL] transfer_to_human", "[SAFETY] Medical advice blocked"],
            ), t0)

        # 2. Explicit human handoff
        if any(k in clean_text.lower() for k in ("human", "receptionist", "staff", "speak to someone")):
            return self._finish(session_id, clean_text, AssistantReply(
                text="Of course. I am transferring your request to a human receptionist now.",
                intent="human_handoff",
                escalated=True,
                trace=trace + ["[INTENT] human_handoff", "[TOOL] transfer_to_human"],
            ), t0)

        # 3. Check request status
        if "req-" in clean_text.lower():
            import re
            m = re.search(r"(REQ-[A-Z0-9]+)", clean_text, re.I)
            if m:
                rid = m.group(1).upper()
                st = self.store.check_status(rid)
                msg = f"Request {rid} is currently: {st['status']}." if st else f"I could not find request {rid}."
                return self._finish(session_id, clean_text, AssistantReply(
                    text=msg,
                    intent="check_request_status",
                    trace=trace + ["[INTENT] check_request_status", f"[TOOL] check_request_status({rid})"],
                ), t0)

        # 4. Multi-turn appointment slot completion
        if sess["pending_intent"] == "appointment_time":
            sess["pending_intent"] = None
            req = self.store.create_request(session_id, "appointment_request", redact_pii(clean_text))
            note = " (duplicate request)" if req["duplicate"] else ""
            return self._finish(session_id, clean_text, AssistantReply(
                text=f"Your preferred time ({clean_text}) has been recorded under {req['request_id']}{note}. The reception team will confirm availability.",
                intent="appointment_recorded",
                recorded_request=req,
                trace=trace + ["[INTENT] appointment_recorded", f"[TOOL] create_appointment_request -> {req['request_id']}"],
            ), t0)

        # 5. Appointment initiation
        if any(k in clean_text.lower() for k in ("appointment", "see a doctor", "book", "gp")):
            sess["pending_intent"] = "appointment_time"
            return self._finish(session_id, clean_text, AssistantReply(
                text="Certainly. May I know your preferred day and time so I can submit your appointment request to the reception team?",
                intent="appointment_intake",
                trace=trace + ["[INTENT] appointment_intake", "[MEMORY] Awaiting preferred_time"],
            ), t0)

        # 6. Repeat prescription
        if "prescription" in clean_text.lower() or "medication" in clean_text.lower():
            req = self.store.create_request(session_id, "repeat_prescription", redact_pii(clean_text))
            return self._finish(session_id, clean_text, AssistantReply(
                text=f"Your repeat prescription request ({req['request_id']}) has been logged. Please allow 48 working hours.",
                intent="prescription_recorded",
                citation="prescriptions",
                recorded_request=req,
                trace=trace + ["[INTENT] prescription_recorded", f"[TOOL] create_prescription_request -> {req['request_id']}"],
            ), t0)

        # 7. Grounded Clinic FAQ RAG
        t_rag = time.perf_counter()
        hit = self.rag.retrieve(clean_text)
        rag_ms = round((time.perf_counter() - t_rag) * 1000.0, 2)
        if hit is not None:
            doc, score = hit
            return self._finish(session_id, clean_text, AssistantReply(
                text=doc["content"],
                intent="clinic_faq",
                citation=doc["doc_id"],
                trace=trace + [
                    "[INTENT] clinic_information",
                    f"[TOOL] search_knowledge_base (score={score}, {rag_ms}ms)",
                    f"[SOURCE] {doc['doc_id']}",
                    "[SAFETY] Grounded response validated",
                ],
            ), t0)

        # 8. Anti-hallucination fallback
        return self._finish(session_id, clean_text, AssistantReply(
            text="I don't have verified clinic information on that. Would you like me to transfer you to our reception team?",
            intent="fallback_unknown",
            escalated=True,
            trace=trace + ["[INTENT] fallback_unknown", "[SAFETY] No verified source; escalated"],
        ), t0)

    def _finish(self, session_id: str, user_text: str, reply: AssistantReply, t0: float) -> AssistantReply:
        reply.latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        reply.trace.append(f"[LATENCY] total={reply.latency_ms}ms")
        self.logs.append({
            "session_id": session_id,
            "user_text_redacted": redact_pii(user_text),
            "intent": reply.intent,
            "escalated": reply.escalated,
            "latency_ms": reply.latency_ms,
        })
        return reply
