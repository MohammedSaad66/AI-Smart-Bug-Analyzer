import uuid
from fastapi import APIRouter, File, UploadFile, HTTPException, Query, Body, Path
from typing import List, Optional

from app.schemas.bug_schema import (
    BugTextSubmissionRequest,
    BugSubmissionResponse,
    SimilarBugResult,
    SearchRequest,
    IndexDatasetRequest,
    ResolveBugRequest,
    ResolveBugResponse,
    PatternAnalyticsResponse
)
from app.services.cleaner import clean_bug_text
from app.services.chunker import chunk_bug_text
from app.services.vector_store import search_similar_bugs, is_faiss_index_present, add_resolved_bug_to_faiss
from app.services.dataset_loader import load_and_index_kaggle_dataset
from app.services.agent_orchestrator import run_multi_agent_pipeline
from app.services.submission_store import (
    add_submission,
    get_submission_by_id,
    mark_submission_resolved
)
from app.services.analytics_agent import generate_defect_pattern_analytics

router = APIRouter(prefix="/api")

@router.get("/health")
def health_check():
    """Returns backend status and index state."""
    return {
        "status": "online",
        "service": "AI Smart Bug Analyzer API",
        "milestone": 4,
        "faiss_index_ready": is_faiss_index_present()
    }

@router.post("/bugs/submit-text", response_model=BugSubmissionResponse)
def submit_bug_text(payload: BugTextSubmissionRequest):
    """
    Submits raw bug report text / stack trace.
    Performs data cleaning, text chunking, FAISS RAG retrieval, Multi-Agent Orchestration,
    and persists submission for Defect Pattern Analytics.
    """
    raw_text = payload.text
    if not raw_text or len(raw_text.strip()) < 5:
        raise HTTPException(status_code=400, detail="Bug report text must be at least 5 characters long.")
        
    cleaned = clean_bug_text(raw_text)
    chunks = chunk_bug_text(cleaned)
    similar_bugs = search_similar_bugs(cleaned, top_k=3)
    
    similar_bugs_dicts = similar_bugs if similar_bugs else []
    agent_analysis = run_multi_agent_pipeline(
        raw_text=raw_text,
        cleaned_text=cleaned,
        similar_bugs=similar_bugs_dicts
    )
    
    submission_id = f"SUB-{uuid.uuid4().hex[:8].upper()}"
    
    response = BugSubmissionResponse(
        submission_id=submission_id,
        original_length=len(raw_text),
        cleaned_text=cleaned,
        chunks=chunks,
        similar_bugs=similar_bugs,
        analysis=agent_analysis,
        message="Bug report successfully processed, chunked, RAG queried, and triaged via Multi-Agent pipeline."
    )

    # Persist in submission store for analytics
    add_submission({
        "submission_id": submission_id,
        "title": payload.title or "Untitled Bug Report",
        "cleaned_text": cleaned,
        "status": "open",
        "analysis": agent_analysis.model_dump()
    })
    
    return response

@router.post("/bugs/upload-file", response_model=BugSubmissionResponse)
async def upload_bug_file(file: UploadFile = File(...)):
    """
    Uploads a .log or .txt bug report file.
    Reads file, performs data cleaning, chunking, FAISS RAG retrieval, Multi-Agent Orchestration,
    and persists submission for analytics.
    """
    filename = file.filename or ""
    if not (filename.endswith(".txt") or filename.endswith(".log")):
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Please upload a .txt or .log file."
        )
        
    content_bytes = await file.read()
    try:
        raw_text = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raw_text = content_bytes.decode("latin-1", errors="ignore")
        
    cleaned = clean_bug_text(raw_text)
    chunks = chunk_bug_text(cleaned)
    similar_bugs = search_similar_bugs(cleaned, top_k=3)
    
    similar_bugs_dicts = similar_bugs if similar_bugs else []
    agent_analysis = run_multi_agent_pipeline(
        raw_text=raw_text,
        cleaned_text=cleaned,
        similar_bugs=similar_bugs_dicts
    )
    
    submission_id = f"FILE-{uuid.uuid4().hex[:8].upper()}"
    
    response = BugSubmissionResponse(
        submission_id=submission_id,
        original_length=len(raw_text),
        cleaned_text=cleaned,
        chunks=chunks,
        similar_bugs=similar_bugs,
        analysis=agent_analysis,
        message=f"File '{filename}' successfully ingested, RAG queried, and triaged via Multi-Agent pipeline."
    )

    # Persist in submission store for analytics
    add_submission({
        "submission_id": submission_id,
        "title": f"Uploaded File: {filename}",
        "cleaned_text": cleaned,
        "status": "open",
        "analysis": agent_analysis.model_dump()
    })

    return response

@router.post("/bugs/{submission_id}/resolve", response_model=ResolveBugResponse)
def resolve_bug(
    submission_id: str = Path(..., description="ID of the bug submission to resolve"),
    payload: ResolveBugRequest = Body(...)
):
    """
    Knowledge Base Growth Mechanism (Milestone 4):
    Marks a bug submission as 'resolved' with user's actual fix details,
    and indexes the resolved bug + fix into FAISS vector store for future RAG retrieval.
    """
    submission = get_submission_by_id(submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail=f"Submission '{submission_id}' not found.")

    # Determine fix details
    user_fix = payload.actual_fix
    if not user_fix or not user_fix.strip():
        # Fallback to recommended fix from analysis if provided
        analysis = submission.get("analysis") or {}
        remediation = analysis.get("remediation") or {}
        user_fix = remediation.get("actionable_fix") or "Resolved by developer verification."

    # 1. Update status in submission store
    updated_sub = mark_submission_resolved(submission_id, actual_fix=user_fix)

    # 2. Add resolved bug to FAISS vector index (Knowledge Base Growth)
    title = submission.get("title", f"Resolved Defect {submission_id}")
    description = submission.get("cleaned_text", "")
    kb_success = add_resolved_bug_to_faiss(
        submission_id=submission_id,
        title=title,
        description=description,
        resolution=user_fix
    )

    return ResolveBugResponse(
        submission_id=submission_id,
        status="resolved",
        actual_fix=user_fix,
        kb_updated=kb_success,
        message=f"Submission '{submission_id}' marked as resolved. Knowledge Base updated successfully!"
    )

@router.get("/analytics", response_model=PatternAnalyticsResponse)
def get_analytics():
    """
    Defect Pattern Analytics Endpoint (Milestone 4):
    Surfaces recurring bug themes, high-frequency affected components, severity/priority distributions,
    and systemic root cause patterns across all processed submissions.
    """
    return generate_defect_pattern_analytics()

@router.post("/dataset/index")
def index_dataset(payload: Optional[IndexDatasetRequest] = Body(default=None)):
    """
    Triggers Kaggle dataset download (via kagglehub) and builds/updates FAISS vector index.
    """
    limit = payload.limit if payload else 500
    force_reindex = payload.force_reindex if payload else False
    result = load_and_index_kaggle_dataset(sample_limit=limit, force_reindex=force_reindex)
    return result



@router.post("/bugs/search", response_model=List[SimilarBugResult])
def search_bugs(payload: SearchRequest):
    """
    Direct endpoint to perform vector similarity search on historical vector DB.
    """
    results = search_similar_bugs(payload.query, top_k=payload.top_k)
    return results
