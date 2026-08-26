from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router

app = FastAPI(
    title="AI Smart Bug Analyzer & Fix Advisor",
    description="Backend API for bug report ingestion, preprocessing, chunking, FAISS RAG similarity retrieval, and Multi-Agent Orchestration.",
    version="2.0.0"
)

# Explicit CORS configuration for local frontend origins
ALLOWED_ORIGINS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(api_router)

@app.get("/")
def root():
    return {
        "message": "Welcome to AI Smart Bug Analyzer & Fix Advisor API",
        "docs_url": "/docs",
        "health_check": "/api/health"
    }

# TODO (Milestone 2): Include multi-agent analysis routes (Log Agent, Duplicate Agent, Root Cause Agent)
# TODO (Milestone 3): Include remediation & priority routing endpoints
# TODO (Milestone 4): Include pattern analytics endpoints

