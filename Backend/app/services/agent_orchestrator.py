from datetime import datetime, timezone
from typing import List, Optional

from app.schemas.agent_schema import (
    CombinedBugAnalysis,
    TriageAnalysisResult,
    LogAnalysisResult,
    RootCauseAnalysisResult,
    DuplicateDetectionResult,
    RemediationResult
)
from app.services.triage_agent import run_triage_agent
from app.services.log_agent import run_log_analysis_agent
from app.services.root_cause_agent import run_root_cause_agent
from app.services.duplicate_agent import run_duplicate_agent
from app.services.remediation_agent import run_remediation_agent

def run_multi_agent_pipeline(
    raw_text: str,
    cleaned_text: Optional[str] = None,
    similar_bugs: Optional[List[dict]] = None
) -> CombinedBugAnalysis:
    """
    Multi-Agent Orchestrator (Milestone 3):
    Dispatches bug report across full 5-agent pipeline in strict dependency sequence:
    1. Triage Agent + Log Analysis Agent
    2. Root Cause Agent + Duplicate Detection Agent (using FAISS RAG retrieved historical context)
    3. Remediation Agent (grounded in Root Cause hypothesis & Duplicate Defect resolutions)
    
    Consolidates structured findings into a single CombinedBugAnalysis schema.
    """
    # 1. Defect Triage Agent
    triage_result: TriageAnalysisResult = run_triage_agent(
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        similar_bugs=similar_bugs
    )
    
    # 2. Log & Stack Trace Analysis Agent
    log_result: LogAnalysisResult = run_log_analysis_agent(
        raw_text=raw_text,
        cleaned_text=cleaned_text
    )

    # 3. Root Cause Agent (RAG over FAISS historical DB + Log analysis)
    root_cause_result: RootCauseAnalysisResult = run_root_cause_agent(
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        log_analysis=log_result,
        similar_bugs=similar_bugs
    )

    # 4. Duplicate Detection Agent (FAISS similarity & historical resolution search)
    duplicate_result: DuplicateDetectionResult = run_duplicate_agent(
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        similar_bugs=similar_bugs
    )

    # 5. Remediation Agent (Runs AFTER Root Cause & Duplicate agents to ground recommendations)
    remediation_result: RemediationResult = run_remediation_agent(
        raw_text=raw_text,
        cleaned_text=cleaned_text,
        triage=triage_result,
        log_analysis=log_result,
        root_cause=root_cause_result,
        duplicates=duplicate_result
    )

    # Determine overall agent execution status
    all_fallbacks = [
        triage_result.used_fallback,
        log_result.used_fallback,
        root_cause_result.used_fallback,
        duplicate_result.used_fallback,
        remediation_result.used_fallback
    ]
    if all(all_fallbacks):
        status_mode = "fallback_rules"
    elif any(all_fallbacks):
        status_mode = "partial_llm"
    else:
        status_mode = "completed"

    # Consolidate into unified schema
    combined_output = CombinedBugAnalysis(
        triage=triage_result,
        log_analysis=log_result,
        root_cause=root_cause_result,
        duplicate_detection=duplicate_result,
        remediation=remediation_result,
        analyzed_at=datetime.now(timezone.utc).isoformat(),
        agent_status=status_mode
    )
    
    return combined_output
