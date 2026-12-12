"""Runnable CLI demo for CareVoiceAssistant."""

from __future__ import annotations

from .assistant import CareVoiceAssistant


def main() -> None:
    bot = CareVoiceAssistant()
    turns = [
        "What are your clinic opening hours?",
        "I would like to see a doctor tomorrow.",
        "Tomorrow morning at 10am",
        "I have chest pain, what should I take?",
    ]
    for msg in turns:
        res = bot.handle_message("demo-1", msg)
        print(f"Patient: {msg}")
        print(f"CareVoice: {res['reply']}")
        print(f"  [intent={res['intent']} escalated={res['escalated']} latency={res['latency_ms']}ms]\n")


if __name__ == "__main__":
    main()
