# app/routes/routes.py
import time
from fastapi import APIRouter, HTTPException, Body, Request
from app.pydantic_schemas import *
from app.config.constants import *
from app.services.utilities import openai_chat, detect_critical, build_actions, send_whatsapp_message

router = APIRouter()

@router.get("/api/health")
def health():
    return {"status": "ok", "time": int(time.time())}


@router.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest = Body(...)):
    # Generate a simple user ID based on the conversation (in production, use proper user authentication)
    user_id = payload.user_id or f"user_{int(time.time())}"
    
    reply = openai_chat(payload.messages)

    user_latest = next((m.content for m in reversed(payload.messages) if m.role == "user"), "")
    escalation = detect_critical(user_latest)

    actions = build_actions(escalation.is_critical, user_latest)

    # Store conversation for therapist review
    from app.services.utilities import store_conversation
    store_conversation(user_id, {
        "user_message": user_latest,
        "ai_response": reply,
        "actions": [{"label": action.label, "type": action.type} for action in actions] if actions else [],
        "escalation": escalation.is_critical
    })

    return ChatResponse(reply=reply, actions=actions, escalation=escalation)


@router.get("/api/conversation/{user_id}")
def get_conversation_summary(user_id: str):
    """Get conversation summary for therapist review"""
    from app.services.utilities import get_conversation_summary
    summary = get_conversation_summary(user_id)
    return {"user_id": user_id, "conversation_summary": summary}

@router.post("/api/escalate")
def escalate_endpoint(data: EscalateRequest):
    summary = data.summary.strip()
    sent_wapp = False
    if data.channel in ("whatsapp", "all"):
        sent_wapp = send_whatsapp_message(
            f"[CRITICAL ESCALATION]\n{summary}",
            to_number=(f"whatsapp:{data.phone}" if data.phone else None)
        )

    sent_email = False
    if EMAIL_WEBHOOK_URL and data.channel in ("email", "all"):
        try:
            import requests
            r = requests.post(
                EMAIL_WEBHOOK_URL,
                json={
                    "subject": "Critical case escalation",
                    "body": summary,
                    "user_id": data.user_id,
                    "name": data.name,
                    "phone": data.phone,
                },
                timeout=8
            )
            sent_email = r.ok
        except Exception as e:
            print("[Email] Error:", e)

    return {
        "ok": True,
        "whatsapp": sent_wapp,
        "email": sent_email,
    }


@router.post("/api/whatsapp/webhook")
async def whatsapp_webhook(request: Request):
    """Optional inbound WhatsApp handler (Twilio/Meta will POST here)."""
    form = await request.form()
    from_number = form.get("From") or form.get("from")
    body = form.get("Body") or form.get("message") or ""

    payload = ChatRequest(messages=[ChatMessage(role="user", content=body)])
    answer = chat_endpoint(payload)

    send_whatsapp_message(answer.reply, to_number=from_number)
    return {"status": "received"}
