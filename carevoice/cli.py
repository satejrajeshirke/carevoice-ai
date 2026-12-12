"""Runnable CLI demo for CareVoiceAssistant."""

from __future__ import annotations

from .assistant import CareVoiceAssistant


def main() -> None:
    bot = CareVoiceAssistant()
    prompts = [
        "What are your clinic opening hours?",
        "I would like to see a doctor tomorrow.",
        "Tomorrow morning",
        "Can you diagnose my chest pain?",
    ]
    for p in prompts:
        rep = bot.handle_message("cli-demo", p)
        print(f"Patient: {p}")
        print(f"CareVoice ({rep.intent}, {rep.latency_ms}ms, escalated={rep.escalated}): {rep.text}\n")


if __name__ == "__main__":
    main()
