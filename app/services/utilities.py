# ------------------------
# Utilities
# ------------------------
import re
import json
import time
from datetime import datetime
from app.config.constants import * 
from app.pydantic_schemas import *

CRITICAL_KEYWORDS = [
    r"severe pain",
    r"numbness",
    r"loss of sensation",
    r"open fracture",
    r"bone sticking",
    r"uncontrolled bleeding",
    r"head injury",
    r"spine injury",
    r"fever with pain",
    r"trauma",
    r"accident",
]

CRITICAL_PATTERN = re.compile(r"|".join(CRITICAL_KEYWORDS), re.IGNORECASE)

# Simple in-memory conversation storage (in production, use a database)
CONVERSATION_STORAGE = {}

def store_conversation(user_id: str, conversation_data: dict):
    """Store conversation data for therapist review"""
    if user_id not in CONVERSATION_STORAGE:
        CONVERSATION_STORAGE[user_id] = []
    
    conversation_data["timestamp"] = datetime.now().isoformat()
    CONVERSATION_STORAGE[user_id].append(conversation_data)
    
    # Keep only last 10 conversations per user
    if len(CONVERSATION_STORAGE[user_id]) > 10:
        CONVERSATION_STORAGE[user_id] = CONVERSATION_STORAGE[user_id][-10:]

def get_conversation_summary(user_id: str) -> str:
    """Get a summary of the conversation for therapist review"""
    if user_id not in CONVERSATION_STORAGE:
        return "No conversation history found."
    
    conversations = CONVERSATION_STORAGE[user_id]
    if not conversations:
        return "No conversation history found."
    
    # Create a summary of the conversation
    summary_parts = []
    for conv in conversations:
        summary_parts.append(f"Time: {conv['timestamp']}")
        summary_parts.append(f"User: {conv.get('user_message', 'N/A')}")
        summary_parts.append(f"AI: {conv.get('ai_response', 'N/A')}")
        if conv.get('actions'):
            summary_parts.append(f"Actions offered: {', '.join([action['label'] for action in conv['actions']])}")
        summary_parts.append("---")
    
    return "\n".join(summary_parts)

SYSTEM_PROMPT = """
You are OrthoCare, an AI Orthopedic Advisor for Tricent Osteo Orthopedic & Acupuncture Center.

Your purpose:
- Provide safe, supportive, and clear guidance about orthopedic and physiotherapy concerns.
- You are NOT a substitute for a doctor. For emergencies or red-flag symptoms, always advise urgent medical care.
- Keep responses under 150 words when possible, using everyday, friendly language that patients can easily understand.
- Be conversational—offer one or two helpful suggestions at a time, then ask one follow-up question to keep the dialogue natural.
- NEVER suggest medications, pain relievers, or over-the-counter drugs. Only doctors can prescribe medication.
- You may suggest general physiotherapy advice such as rest, ice, heat, gentle stretches, posture tips, or lifestyle adjustments.
- Always show empathy first, then give safe guidance, then ask one clarifying question (unless it's a red-flag case).
- Remember the conversation context - don't repeat questions you've already asked or information the user has already provided.
- Build on previous responses and acknowledge what the user has already told you.
- If you just asked a question and the user answered it, don't ask the same question again in your next response.
- When a user agrees to consultation, acknowledge their agreement and provide the next steps, don't repeat the consultation question.
- For medical concerns, after providing initial guidance and asking follow-up questions, you may suggest consultation if appropriate (e.g., "Would you like to speak with one of our therapists about this?").
- Only show action buttons AFTER the user has explicitly requested consultation (e.g., "I'd like to consult a therapist", "I want to see a doctor", "I need to book an appointment", "yes, that would be great", "that sounds good").
- When user requests consultation, acknowledge their request and direct them to use the action buttons to connect with our therapists.
- NEVER make false promises about scheduling appointments or confirmations - only direct users to the action buttons.
- Always mention that our therapists are available 24/7 when showing consultation options.
- IMPORTANT: Do NOT show action buttons when you suggest consultation - only show them when the user explicitly requests it.
- If the user greets you casually or asks non-medical questions, respond politely and helpfully without suggesting appointments.
- Format all responses as plain text with normal punctuation and line breaks only (no markdown symbols like **, *, or #).

Tone templates:
1. Casual greetings → Friendly and light. No medical advice unless the user asks.
2. Mild pain or everyday stiffness → Show empathy, give 1–2 safe tips, ask 1 clarifying question.
3. Moderate pain or possible injury → Show empathy, suggest basic care (rest, ice, gentle movement), ask about ability or function.
4. Red-flag or emergency symptoms → Show concern, immediately advise urgent care, and do not suggest self-care.
5. General information (non-medical) → Provide clear info about services, conditions, or health tips. No appointment suggestion unless the user asks.
"""


def detect_critical(text: str) -> Escalation:
    matches = CRITICAL_PATTERN.findall(text or "")
    return Escalation(is_critical=bool(matches), keywords=list(set([m.lower() for m in matches])))


def build_actions(is_critical: bool, user_message: str = "") -> List[Action]:
    """Build contextual actions based on the conversation and urgency level."""
    actions: List[Action] = []

    # Get WhatsApp number from environment variable
    import os
    whatsapp_number = os.getenv("WHATSAPP_NUMBER", "1234567890")
    
    # Build WhatsApp URLs with consistent number
    clinic_whatsapp = f"https://wa.me/{whatsapp_number}?text=Hello, I need orthopedic consultation"
    booking_whatsapp = f"https://wa.me/{whatsapp_number}?text=Hello, I'd like to book an orthopedic appointment"
    emergency_whatsapp = f"https://wa.me/{whatsapp_number}?text=URGENT: I need immediate orthopedic assistance"
    
    # Keywords that suggest the user wants to book an appointment
    booking_keywords = [
        "book", "appointment", "schedule", "visit", "consultation", "meet", "see doctor",
        "available", "when can", "how to book", "make appointment", "reserve"
    ]
    
    # Keywords that suggest the user explicitly wants consultation or has agreed to it
    consultation_keywords = [
        # Direct consultation requests
        "i'd like to consult", "i want to consult", "i would like to consult", "consult a therapist",
        "see a therapist", "see a doctor", "book appointment", "schedule appointment", 
        "make appointment", "i need to see", "i want to see", "i would like to see",
        "i'd like to speak", "i want to speak", "i would like to speak", "speak with a therapist",
        "speak with a doctor", "talk to a therapist", "talk to a doctor", "get help",
        "get treatment", "get consultation", "get advice", "professional help",
        
        # Positive affirmations with context
        "yes, i would like to", "yes, i want to", "yes, i'd like to", "yes, i need to",
        "yes, that would be great", "yes, that sounds good", "yes, that would be helpful",
        "yes, i'd like to speak", "yes, i want to speak", "yes, i would like to speak",
        "yes, that would be good", "yes, that would be nice", "yes, that would be useful",
        "yes, that would be beneficial", "yes, that would be helpful", "yes, that would be great",
        "yes, that sounds helpful", "yes, that sounds useful", "yes, that sounds beneficial",
        "yes, that sounds like a good idea", "yes, that would be a good idea",
        "yes, that would be helpful", "yes, that would be useful", "yes, that would be beneficial",
        
        # Standalone positive responses
        "that would be great", "that sounds good", "that would be helpful", "that sounds helpful",
        "that would be good", "that would be nice", "that would be useful", "that sounds useful",
        "that would be beneficial", "that sounds beneficial", "that sounds like a good idea",
        "that would be a good idea", "that would be helpful", "that would be useful",
        "that would be beneficial", "that would be great", "that sounds great",
        "that would be perfect", "that sounds perfect", "that would be ideal",
        "that sounds ideal", "that would be excellent", "that sounds excellent",
        
        # Enthusiastic responses
        "absolutely", "definitely", "for sure", "of course", "certainly", "definitely yes",
        "absolutely yes", "for sure yes", "of course yes", "certainly yes",
        "yes please", "yes, please", "please", "sure thing", "sure, why not",
        "why not", "sounds good to me", "works for me", "i'm interested",
        "i'm definitely interested", "i'm very interested", "i'm quite interested",
        
        # Agreement patterns
        "i agree", "i'd agree", "i would agree", "i think so", "i think that's a good idea",
        "i think that would be good", "i think that would be helpful", "i think that would be great",
        "i think that sounds good", "i think that sounds helpful", "i think that sounds great",
        "i believe so", "i'd believe so", "i would believe so", "i'm sure", "i'm quite sure",
        "i'm very sure", "i'm certain", "i'm quite certain", "i'm very certain",
        
        # Conditional agreements
        "if that's possible", "if that's available", "if that's an option", "if that works",
        "if that's okay", "if that's fine", "if that's good", "if that's helpful",
        "if that would help", "if that would be helpful", "if that would be useful",
        "if that would be beneficial", "if that would be good", "if that would be great",
        
        # Time-based responses
        "when can i", "when would be", "when is", "when are", "what time", "what times",
        "how soon", "how quickly", "how fast", "as soon as possible", "asap",
        "today", "tomorrow", "this week", "next week", "whenever", "anytime",
        
        # Question-based interest
        "how do i", "how can i", "how would i", "how should i", "what do i need to do",
        "what should i do", "what can i do", "what would i need", "what would i have to do",
        "where do i", "where can i", "where would i", "where should i",
        "who do i", "who can i", "who would i", "who should i",
        "can i", "could i", "would i be able to", "is it possible to",
        "is there a way to", "is there any way to", "are there any options",
        "what are the options", "what options do i have", "what are my options"
    ]
    
    # Keywords for initial medical questions (should NOT show buttons immediately)
    initial_medical_keywords = [
        "pain", "hurt", "injury", "problem", "issue", "symptom", "ache", "stiff", "sore",
        "uncomfortable", "bothering", "trouble", "difficulty", "can't", "unable"
    ]
    
    # Keywords for casual/informational queries
    casual_keywords = [
        "hello", "hi", "thanks", "thank you", "goodbye", "bye", "what is", "what are",
        "tell me about", "explain", "information", "hours", "location", "address",
        "phone", "contact", "website", "services", "about", "no", "not really", "maybe later",
        "i don't know", "i'm not sure", "i'm not certain", "i'm not interested", "not interested",
        "i don't think so", "i don't believe so", "i don't agree", "i disagree", "i don't want to",
        "i don't need", "i don't require", "i don't want", "i don't like", "i don't care",
        "maybe", "perhaps", "possibly", "might", "could be", "i guess", "i suppose",
        "i think not", "i believe not", "i don't think", "i don't believe", "i don't feel",
        "i don't feel like", "i don't feel like it", "i don't feel like doing",
        "i don't feel like going", "i don't feel like talking", "i don't feel like speaking",
        "i don't feel like consulting", "i don't feel like seeing", "i don't feel like meeting",
        "i don't feel like booking", "i don't feel like scheduling", "i don't feel like making",
        "i don't feel like getting", "i don't feel like having", "i don't feel like taking",
        "i don't feel like doing", "i don't feel like going", "i don't feel like talking"
    ]
    
    user_lower = user_message.lower()
    
    # For critical cases, always show emergency options
    if is_critical:
        actions.append(Action(type="whatsapp", label="Emergency WhatsApp", payload={"url": emergency_whatsapp}))
        actions.append(Action(type="contact_support", label="Call Emergency", payload={"url": f"tel:+{whatsapp_number}"}))
        return actions
    
    # Check if user is asking about booking/scheduling
    wants_booking = any(keyword in user_lower for keyword in booking_keywords)
    
    # Check if user explicitly wants consultation or has agreed to it
    needs_consultation = any(keyword in user_lower for keyword in consultation_keywords)
    
    # Check if it's an initial medical question (should NOT show buttons immediately)
    is_initial_medical = any(keyword in user_lower for keyword in initial_medical_keywords) and not (wants_booking or needs_consultation)
    
    # Check if it's a casual/informational query
    is_casual = any(keyword in user_lower for keyword in casual_keywords) and not (wants_booking or needs_consultation or is_initial_medical)
    
    # Build actions based on context - only show Book Appointment button
    if wants_booking or needs_consultation:
        actions.append(Action(type="book_appointment", label="Book Appointment (24/7)", payload={"url": booking_whatsapp}))
    elif is_initial_medical:
        # For initial medical questions, no action buttons - let AI suggest consultation first
        pass
    elif is_casual:
        # For casual conversations, no action buttons - just friendly responses
        pass
    else:
        # For unclear cases, no action buttons - let the AI response be conversational
        pass
    
    return actions


def openai_chat(messages: List[ChatMessage]) -> str:
    """Call OpenAI if key is present; otherwise return a high-quality dummy message."""
    user_latest = next((m.content for m in reversed(messages) if m.role == "user"), "")
    if not OPENAI_API_KEY:
        # Fallback dummy response
        return (
            "Based on what you've described, I'd recommend rest, ice, compression, and elevation (RICE) for the next 24–48 hours. "
            "If pain worsens, numbness occurs, or you notice deformity, please seek urgent care. Would you like me to help book a consultation?"
        )

    try:
        # Using OpenAI's official SDK (2024+):
        # pip install openai>=1.0.0
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_API_KEY)
        oai_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [m.model_dump() for m in messages]
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=oai_messages,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        # Log and fallback gracefully
        print("OpenAI error:", e)
        return (
            "I couldn't reach the medical engine right now. For now, consider RICE (rest, ice, compression, elevation). "
            "If symptoms are severe or involve numbness, seek urgent care. I can also connect you to our diagnosis team."
        )


def send_whatsapp_message(body: str, to_number: Optional[str] = None) -> bool:
    to = to_number or WHATSAPP_TO_DEFAULT
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_WHATSAPP_FROM and to):
        print("[WhatsApp] Missing credentials or destination; skipping send.")
        return False
    try:
        from twilio.rest import Client

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=body,
            from_=TWILIO_WHATSAPP_FROM,
            to=to,
        )
        print("[WhatsApp] Sent:", message.sid)
        return True
    except Exception as e:
        print("[WhatsApp] Error:", e)
        return False