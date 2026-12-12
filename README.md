# CareVoice AI — Healthcare Voice & Text Receptionist

AI Healthcare Receptionist prototype inspired by NHS GP administrative workflows (Voice + Text UI, Grounded Clinic RAG, Appointment & Repeat-Prescription Intake, Medical-Advice Guardrails, Human Handoff, and Latency Telemetry).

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
Open `http://127.0.0.1:8000` in Chrome/Edge and click **Speak** to demo live microphone STT + TTS.
