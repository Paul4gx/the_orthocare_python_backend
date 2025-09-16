import os
from dotenv import load_dotenv
load_dotenv()
# ------------------------------
# OpenAI (optional, only if AI features are needed)
# ------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# ------------------------------
# WhatsApp Escalation (via Twilio or other provider)
# ------------------------------
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "")  # e.g. 'whatsapp:+14155238886'
WHATSAPP_TO_DEFAULT = os.getenv("WHATSAPP_TO_DEFAULT", "")    # e.g. 'whatsapp:+2348XXXXXXX'

# ------------------------------
# Email Escalation Webhook (replace with your email provider or internal service)
# ------------------------------
EMAIL_WEBHOOK_URL = os.getenv("EMAIL_WEBHOOK_URL", "")

# ------------------------------
# CORS Settings (comma-separated env var -> list)
# ------------------------------
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,https://tricentosteo.com"
).split(",")

ALLOWED_ORIGINS = [origin.strip() for origin in ALLOWED_ORIGINS if origin.strip()]

