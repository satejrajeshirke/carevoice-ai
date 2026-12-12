# CareVoice AI — Healthcare Voice & Text Receptionist

AI Healthcare Receptionist prototype inspired by NHS GP reception workflows, featuring grounded clinic RAG, appointment & repeat-prescription intake, medical-advice guardrails, human handoff, PII-redacted logs, and latency tracking.

## Run Tests & CLI Demo

```bash
cd carevoice-ai
python -m unittest discover -s tests -v
python -m carevoice.cli
```

## Run Live Voice + Text Web UI

```bash
pip install -r requirements.txt
uvicorn carevoice.main:app --reload
```
Open `http://127.0.0.1:8000` in Chrome/Edge and click **Mic** for live voice input + speech output.
