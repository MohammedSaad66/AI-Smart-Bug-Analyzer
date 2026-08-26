import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Ensure Backend folder is in sys.path so app.* imports work regardless of launch directory
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.routes import router as api_router

app = FastAPI(
    title="AI Smart Bug Analyzer & Fix Advisor",
    description="Backend API for bug report ingestion, preprocessing, chunking, FAISS RAG similarity retrieval, and Multi-Agent Orchestration.",
    version="2.0.0"
)

# Explicit CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# Mount Frontend static files
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "Frontend"

if FRONTEND_DIR.exists():
    if (FRONTEND_DIR / "css").exists():
        app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    if (FRONTEND_DIR / "js").exists():
        app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

    @app.get("/", include_in_schema=False)
    def serve_frontend():
        index_file = FRONTEND_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return {
            "message": "Welcome to AI Smart Bug Analyzer & Fix Advisor API",
            "docs_url": "/docs",
            "health_check": "/api/health"
        }
else:
    @app.get("/")
    def root():
        return {
            "message": "Welcome to AI Smart Bug Analyzer & Fix Advisor API",
            "docs_url": "/docs",
            "health_check": "/api/health"
        }


