# main.py
from app.config.constants import *
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routes
from app.routes import router  # <- assuming your file is app/routes/routes.py

app = FastAPI(title="AI Orthopedic Advisor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(router, prefix="")  # prefix="" so /api/... stays the same
