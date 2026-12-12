"""FastAPI app + browser Web Speech API Voice & Text Receptionist UI."""

from __future__ import annotations

from .assistant import CareVoiceAssistant

assistant = CareVoiceAssistant()

HTML_UI = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>CareVoice AI — Healthcare Receptionist</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; background: #0f172a; color: #f8fafc; }
  .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-top: 16px; }
  input, button { padding: 10px 14px; border-radius: 8px; border: none; font-size: 15px; }
  input { width: 68%; background: #0f172a; color: #fff; border: 1px solid #334155; }
  button { background: #38bdf8; color: #0f172a; font-weight: 600; cursor: pointer; margin-left: 6px; }
  .msg { margin: 8px 0; padding: 10px; border-radius: 8px; background: #0f172a; }
  .meta { font-size: 12px; color: #94a3b8; }
</style>
</head>
<body>
  <h2>CareVoice AI — NHS GP Receptionist Prototype</h2>
  <div class="card">
    <input id="msg" placeholder="Ask about opening hours, appointments, prescriptions..." />
    <button onclick="sendMsg()">Send</button>
    <button onclick="startVoice()">Mic</button>
    <div id="chat"></div>
  </div>
<script>
async function sendMsg() {
  const input = document.getElementById('msg');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  const res = await fetch('/chat', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({session_id:'demo', message: text}) });
  const data = await res.json();
  document.getElementById('chat').innerHTML += `<div class="msg"><b>Patient:</b> ${text}<br><b>CareVoice:</b> ${data.reply}<div class="meta">intent=${data.intent} | citation=${data.citation} | escalated=${data.escalated} | latency=${data.latency_ms}ms</div></div>`;
  if ('speechSynthesis' in window) { window.speechSynthesis.speak(new SpeechSynthesisUtterance(data.reply)); }
}
function startVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert('Use Chrome/Edge for Web Speech API'); return; }
  const rec = new SR();
  rec.onresult = (e) => { document.getElementById('msg').value = e.results[0][0].transcript; sendMsg(); };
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
    def home():
        return HTML_UI

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat")
    def chat(req: ChatRequest):
        return assistant.handle_message(req.session_id, req.message)

except ImportError:
    app = None
