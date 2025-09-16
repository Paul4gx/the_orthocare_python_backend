"""
AI Orthopedic Advisor – Python Backend (FastAPI)
================================================

Features
- POST /api/chat : chat endpoint for Next.js widget (with critical-case detection)
- GET  /api/health : health check
- POST /api/escalate : escalate a case (WhatsApp + email hooks)
- POST /api/whatsapp/webhook : WhatsApp inbound webhook (optional)
- CORS enabled for your Next.js domain(s)
- Uses OpenAI if OPENAI_API_KEY is set, otherwise returns a smart dummy reply
- Clean JSON response format with quick-action chips

How to run locally
------------------
1) Create a virtualenv and install deps (see requirements.txt at bottom)
2) Set env vars (see .env example below)
3) uvicorn main:app --reload

Deploy quick tips
-----------------
- Render / Railway: set START COMMAND to `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Cloud Run: containerize with the provided Dockerfile snippet in comments

Response schema returned to the widget
-------------------------------------
{
  "reply": "string",
  "actions": [ {"type":"book_appointment"|"contact_support"|"whatsapp", "label":"string", "payload":{...}} ],
  "escalation": { "is_critical": bool, "keywords": [ ... ] }
}
"""

# ------------------------
# Dockerfile (optional) for Cloud Run / any container host
# ------------------------
DOCKERFILE_EXAMPLE = r"""
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
"""

# ------------------------
# cURL examples for quick testing
# ------------------------
CURL_CHAT = r"""
curl -X POST https://<your-host>/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
        "messages": [
          {"role":"user", "content":"I twisted my ankle playing football. It is very painful and a bit swollen."}
        ]
      }'
"""

CURL_ESCALATE = r"""
curl -X POST https://<your-host>/api/escalate \
  -H 'Content-Type: application/json' \
  -d '{
        "user_id": "u_123",
        "name": "John Doe",
        "phone": "+2348000000000",
        "summary": "Patient reports severe pain and numbness after trauma. Needs urgent triage.",
        "channel": "all"
      }'
"""
