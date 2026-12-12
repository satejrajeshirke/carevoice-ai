"""FastAPI server + browser Voice/Text Receptionist UI (Web Speech API STT & TTS)."""

from __future__ import annotations

from .assistant import CareVoiceAssistant

assistant = CareVoiceAssistant()

HTML_UI = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>CareVoice AI — Healthcare Voice Receptionist</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; background: #0f172a; color: #f8fafc; }
    .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 16px; }
    #log { min-height: 220px; max-height: 360px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
    .msg { padding: 10px 14px; border-radius: 10px; max-width: 85%; }
    .user { background: #2563eb; align-self: flex-end; }
    .bot { background: #334155; align-self: flex-start; }
    .meta { font-size: 12px; color: #94a3b8; margin-top: 4px; }
    .row { display: flex; gap: 8px; }
    input { flex: 1; padding: 10px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; }
    button { padding: 10px 14px; border-radius: 8px; border: none; cursor: pointer; background: #22c55e; color: #0f172a; font-weight: 600; }
    button.mic { background: #38bdf8; }
  </style>
</head>
<body>
  <h2>CareVoice AI — Healthcare Voice Receptionist</h2>
  <div class="card" id="log"></div>
  <div class="row">
    <input id="inp" placeholder="Ask about opening hours, appointment request, or prescription..." />
    <button onclick="sendText()">Send</button>
    <button class="mic" onclick="startVoice()">Speak</button>
  </div>
  <script>
    const sessionId = "demo-" + Math.random().toString(36).slice(2, 8);
    function addMsg(cls, text, meta="") {
      const d = document.createElement("div");
      d.className = "msg " + cls;
      d.innerHTML = text + (meta ? `<div class="meta">${meta}</div>` : "");
      const log = document.getElementById("log");
      log.appendChild(d);
      log.scrollTop = log.scrollHeight;
    }
    async function send(text) {
      if (!text.trim()) return;
      addMsg("user", text);
      const res = await fetch("/chat", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({session_id: sessionId, message: text})
      });
      const data = await res.json();
      addMsg("bot", data.text, `intent=${data.intent} | latency=${data.latency_ms}ms | escalated=${data.escalated}`);
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(data.text));
      }
    }
    function sendText() {
      const inp = document.getElementById("inp");
      send(inp.value);
      inp.value = "";
    }
    function startVoice() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) { alert("Use Chrome/Edge for Web Speech API."); return; }
      const rec = new SR();
      rec.lang = "en-GB";
      rec.onresult = (e) => send(e.results[0][0].transcript);
      rec.start();
    }
  </script>
</body>
</html>"""

try:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    from pydantic import BaseModel

    app = FastAPI(title="CareVoice AI", version="1.0.0")

    class ChatRequest(BaseModel):
        session_id: str = "default"
        message: str

    @app.get("/", response_class=HTMLResponse)
    def index():
        return HTML_UI

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat")
    def chat(req: ChatRequest):
        reply = assistant.handle_message(req.session_id, req.message)
        return {
            "text": reply.text,
            "intent": reply.intent,
            "escalated": reply.escalated,
            "citation": reply.citation,
            "latency_ms": reply.latency_ms,
            "recorded_request": reply.recorded_request,
            "trace": reply.trace,
        }

except ImportError:
    app = None
